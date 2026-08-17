import time
import logging
import datetime
import threading
from typing import Dict
from ..config import COI_MIN_LOTS
from ..data.instruments import InstrumentMaster
from ..data.strike_selector import select_strikes
from ..engine.coi_prefilter import passes_coi_filter
from ..engine.session_snapshot import SessionSnapshot
from ..data.websocket_client import WebsocketClient
from ..data.bar_aggregator import build_1m_bar, Bar
from ..metrics.greeks import implied_volatility, calculate_greeks
from ..engine.event_processor import process_bar
from ..alerts.notifier import Notifier

logger = logging.getLogger(__name__)

class LiveScanner:
    def __init__(self, kite, notifier: Notifier):
        self.kite = kite
        self.notifier = notifier
        self.im = InstrumentMaster(kite)

        self.tick_buffer = {}
        self.snapshots: Dict[int, SessionSnapshot] = {}
        self.spot_prices = {}
        self.opt_to_spot_token = {}
        self.last_day_volumes = {}

        self.ws_client = None
        self.running = False
        self.last_minute = None
        self.on_bar_processed = None

    def start(self):
        self.im.fetch_and_build()

        self.ws_client = WebsocketClient(
            api_key=self.kite.api_key,
            access_token=self.kite.access_token,
            on_ticks_callback=self._on_ticks
        )
        self.ws_client.start_in_background()
        self.running = True

        self.loop_thread = threading.Thread(target=self._run_loop, daemon=True)
        self.loop_thread.start()

    def stop(self):
        self.running = False
        if self.ws_client:
            self.ws_client.stop()

    def _run_loop(self):
        coi_refresh_interval = 60 * 5
        last_coi_refresh = 0

        while self.running:
            now = time.time()
            if now - last_coi_refresh >= coi_refresh_interval:
                self._refresh_coi_universe()
                last_coi_refresh = now

            self._check_minute_rollover()
            time.sleep(1)

    def _refresh_coi_universe(self):
        logger.info("Refreshing COI Universe...")
        new_tokens = set()

        underlyings = list(self.im.underlying_to_contracts.keys())
        quote_queries = [f"NSE:{u}" for u in underlyings]

        try:
            quotes = {}
            chunk_size = 200
            for i in range(0, len(quote_queries), chunk_size):
                chunk = quote_queries[i:i+chunk_size]
                quotes.update(self.kite.quote(chunk))

            for u in underlyings:
                symbol = f"NSE:{u}"
                if symbol in quotes:
                    spot = quotes[symbol]['last_price']
                    self.spot_prices[u] = spot

                    contracts = self.im.get_contracts_for_underlying(u)
                    selected = select_strikes(spot, contracts)

                    nfo_queries = [f"NFO:{c['tradingsymbol']}" for c in selected]
                    if not nfo_queries: continue

                    nfo_quotes = self.kite.quote(nfo_queries)

                    by_strike = {}
                    for c in selected:
                        st = c['strike']
                        if st not in by_strike: by_strike[st] = []
                        by_strike[st].append(c)

                    for st, str_contracts in by_strike.items():
                        ce_oi = 0
                        pe_oi = 0
                        lot_size = 1
                        tokens_to_add = []

                        for c in str_contracts:
                            ts = f"NFO:{c['tradingsymbol']}"
                            if ts in nfo_quotes:
                                q = nfo_quotes[ts]
                                oi = q.get('oi', 0)
                                if c['instrument_type'] == 'CE': ce_oi = oi
                                elif c['instrument_type'] == 'PE': pe_oi = oi
                                lot_size = c['lot_size']
                                tokens_to_add.append(c)

                        if passes_coi_filter(ce_oi, pe_oi, lot_size, COI_MIN_LOTS):
                            spot_token = None
                            for inst in self.im.instruments:
                                if inst['tradingsymbol'] == u and inst['segment'] == 'NSE':
                                    spot_token = inst['instrument_token']
                                    break

                            if spot_token:
                                new_tokens.add(spot_token)

                            for c in tokens_to_add:
                                t = c['instrument_token']
                                new_tokens.add(t)
                                if spot_token:
                                    self.opt_to_spot_token[t] = spot_token

                                if t not in self.snapshots:
                                    self.snapshots[t] = SessionSnapshot(
                                        instrument_token=t,
                                        tradingsymbol=c['tradingsymbol'],
                                        option_type=c['instrument_type'],
                                        strike=c['strike'],
                                        lot_size=c['lot_size']
                                    )
        except Exception as e:
            logger.error(f"Error during COI refresh: {e}")

        if self.ws_client:
            self.ws_client.update_subscriptions(new_tokens)

    def _on_ticks(self, ticks):
        for tick in ticks:
            token = tick['instrument_token']
            if token not in self.tick_buffer:
                self.tick_buffer[token] = []

            t = dict(tick)
            if 'timestamp' not in t or not t['timestamp']:
                t['timestamp'] = datetime.datetime.now()

            self.tick_buffer[token].append(t)

    def _check_minute_rollover(self):
        now_min = datetime.datetime.now().replace(second=0, microsecond=0)
        if self.last_minute is None:
            self.last_minute = now_min
            return

        if now_min > self.last_minute:
            self._process_bars(self.last_minute)
            self.last_minute = now_min

    def _process_bars(self, minute_ts: datetime.datetime):
        risk_free_rate = 0.07

        for token, snapshot in list(self.snapshots.items()):
            opt_ticks = self.tick_buffer.get(token, [])
            if not opt_ticks:
                continue

            spot_token = self.opt_to_spot_token.get(token)
            if not spot_token:
                self.tick_buffer[token] = []
                continue

            spot_ticks = self.tick_buffer.get(spot_token, [])
            if not spot_ticks:
                self.tick_buffer[token] = []
                continue

            prev_opt_vol = self.last_day_volumes.get(token, 0)
            opt_bar = build_1m_bar(opt_ticks, prev_opt_vol)
            self.last_day_volumes[token] = opt_ticks[-1].get('volume_traded', prev_opt_vol)

            prev_spot_vol = self.last_day_volumes.get(spot_token, 0)
            spot_bar = build_1m_bar(spot_ticks, prev_spot_vol)
            self.last_day_volumes[spot_token] = spot_ticks[-1].get('volume_traded', prev_spot_vol)

            self.tick_buffer[token] = []

            T = 1.0/365.0
            for inst in self.im.instruments:
                if inst['instrument_token'] == token:
                    try:
                        exp_dt = datetime.datetime.strptime(inst['expiry'], "%Y-%m-%d")
                        diff = exp_dt.date() - datetime.datetime.now().date()
                        T = max(diff.days / 365.25, 1e-6)
                    except:
                        pass
                    break

            iv = implied_volatility(
                price=opt_bar.close,
                S=spot_bar.close,
                K=snapshot.strike,
                T=T,
                r=risk_free_rate,
                option_type=snapshot.option_type
            )

            greeks = calculate_greeks(
                S=spot_bar.close,
                K=snapshot.strike,
                T=T,
                r=risk_free_rate,
                sigma=iv,
                option_type=snapshot.option_type
            )

            res = process_bar(snapshot, opt_bar, spot_bar, greeks['delta'])

            for event in res.get('events', []):
                self.notifier.notify(snapshot.tradingsymbol, event)

            if self.on_bar_processed:
                self.on_bar_processed(snapshot, opt_bar.timestamp)

        for spot_token in set(self.opt_to_spot_token.values()):
            if spot_token in self.tick_buffer:
                self.tick_buffer[spot_token] = []
