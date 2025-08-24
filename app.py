from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import httpx, time, os

app = FastAPI(title="CoinGecko Demo")

# CORS liberado para facilitar testes
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Servir /static e index.html
static_path = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_path), name="static")

CACHE_TTL = 30  # segundos
_cache = {"data": None, "ts": 0, "key": ""}

async def fetch_markets(vs="brl", ids="bitcoin,ethereum,solana", percs="24h,7d"):
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": vs,
        "ids": ids,
        "price_change_percentage": percs,
        "order": "market_cap_desc",
        "per_page": max(1, len(ids.split(","))),
        "page": 1,
        "sparkline": "false",
        "locale": "pt",
    }
    headers = {"Accept": "application/json", "User-Agent": "coingecko-fastapi-demo/1.0"}
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(url, params=params, headers=headers)
        if r.status_code != 200:
            raise HTTPException(status_code=502, detail=f"CoinGecko error: {r.text}")
        return r.json()

@app.get("/")
async def root():
    return FileResponse(os.path.join(static_path, "index.html"))

@app.get("/api/markets")
async def markets(vs: str = "brl", ids: str = "bitcoin,ethereum,solana"):
    key = f"{vs}:{ids}"
    now = time.time()
    if _cache["data"] and _cache["key"] == key and (now - _cache["ts"]) < CACHE_TTL:
        return _cache["data"]

    raw = await fetch_markets(vs=vs, ids=ids)
    data = [{
        "id": d.get("id"),
        "symbol": (d.get("symbol") or "").upper(),
        "name": d.get("name"),
        "image": d.get("image"),
        "current_price": d.get("current_price"),
        "market_cap": d.get("market_cap"),
        "price_change_percentage_24h": d.get("price_change_percentage_24h"),
    } for d in raw]

    _cache.update({"data": data, "ts": now, "key": key})
    return data
