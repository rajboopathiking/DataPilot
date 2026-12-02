from fastapi import APIRouter

router = APIRouter(prefix="/track1", tags=["track1"])


@router.get("/ping")
async def ping():
    return {"status": "ok", "message": "track1 server is reachable"}


@router.post("/echo")
async def echo(message: dict):
    text = message.get("text", "")
    return {"echo": text, "length": len(text)}
