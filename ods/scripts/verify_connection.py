import sys
import os

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from ods.auth.kite_session import get_kite_session
import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def verify():
    try:
        logger.info("Initializing Kite session...")
        kite = get_kite_session()

        logger.info("Fetching profile...")
        profile = kite.profile()
        print("--- Kite Profile ---")
        print(profile)

        test_instrument = "NSE:RELIANCE"
        logger.info(f"Fetching quote for {test_instrument}...")
        quote = kite.quote([test_instrument])
        print(f"--- Quote for {test_instrument} ---")
        print(quote)

        if test_instrument in quote and 'instrument_token' in quote[test_instrument]:
            token = quote[test_instrument]['instrument_token']

            to_date = datetime.datetime.now()
            from_date = to_date - datetime.timedelta(days=3)

            logger.info(f"Fetching historical data for token {token} from {from_date.date()} to {to_date.date()}...")
            historical = kite.historical_data(
                instrument_token=token,
                from_date=from_date.strftime("%Y-%m-%d"),
                to_date=to_date.strftime("%Y-%m-%d"),
                interval="minute",
                oi=True
            )
            print("--- Historical Data (First 3 rows) ---")
            for row in historical[:3]:
                print(row)
        else:
            logger.warning(f"Could not get instrument token for {test_instrument} to test historical data.")

        logger.info("Connection verification completed successfully.")

    except Exception as e:
        logger.error(f"Verification failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    verify()
