import math
import scipy.stats as si
import scipy.optimize as opt
import logging

logger = logging.getLogger(__name__)

def bs_call_price(S, K, T, r, sigma):
    if T <= 0: return max(0.0, S - K)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return (S * si.norm.cdf(d1, 0.0, 1.0) - K * math.exp(-r * T) * si.norm.cdf(d2, 0.0, 1.0))

def bs_put_price(S, K, T, r, sigma):
    if T <= 0: return max(0.0, K - S)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return (K * math.exp(-r * T) * si.norm.cdf(-d2, 0.0, 1.0) - S * si.norm.cdf(-d1, 0.0, 1.0))

def implied_volatility(price: float, S: float, K: float, T: float, r: float, option_type: str) -> float:
    if price <= 0 or T <= 0:
        return 0.001

    intrinsic = max(0, S - K) if option_type == 'CE' else max(0, K - S)
    if price < intrinsic:
        return 0.001

    def obj_fun(sigma):
        if option_type == 'CE':
            return bs_call_price(S, K, T, r, sigma) - price
        else:
            return bs_put_price(S, K, T, r, sigma) - price

    try:
        res = opt.brentq(obj_fun, 0.01, 3.0, maxiter=100)
        return res
    except (ValueError, RuntimeError):
        return 0.001

def calculate_greeks(S: float, K: float, T: float, r: float, sigma: float, option_type: str):
    if T <= 0 or sigma <= 0:
        delta = 1.0 if (option_type == 'CE' and S > K) else (-1.0 if (option_type == 'PE' and S < K) else 0.0)
        return {"delta": delta, "gamma": 0.0, "theta": 0.0, "vega": 0.0, "iv": sigma}

    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)

    n_d1 = si.norm.pdf(d1, 0.0, 1.0)

    if option_type == 'CE':
        delta = si.norm.cdf(d1, 0.0, 1.0)
        theta = (- (S * n_d1 * sigma) / (2 * math.sqrt(T))
                 - r * K * math.exp(-r * T) * si.norm.cdf(d2, 0.0, 1.0))
    else:
        delta = si.norm.cdf(d1, 0.0, 1.0) - 1.0
        theta = (- (S * n_d1 * sigma) / (2 * math.sqrt(T))
                 + r * K * math.exp(-r * T) * si.norm.cdf(-d2, 0.0, 1.0))

    gamma = n_d1 / (S * sigma * math.sqrt(T))
    vega = S * n_d1 * math.sqrt(T)

    return {
        "delta": delta,
        "gamma": gamma,
        "theta": theta / 365.0,
        "vega": vega / 100.0,
        "iv": sigma
    }
