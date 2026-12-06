"""Transform the exact stock classes.bed for individual career event prizes."""
import hashlib

STOCK_SHA256 = '6f98f13f55e9f0b2d30a0c32bf6e91a7c8a1e50f49e6ef4a0b0b0de6818493fe'
PATCH = b'''\r\n-- Individual career events: copy prize tables before changing podium awards.\r\nfor class_id = 1, 3 do\r\n    for _, event in pairs(Classes[class_id].Events) do\r\n        local prizes = {}\r\n        for place, value in pairs(event.CupWinnings) do\r\n            prizes[place] = (place == 1 or place == 2 or place == 3) and value * 2 or value\r\n        end\r\n        event.CupWinnings = prizes\r\n    end\r\nend\r\n'''

def transform(data: bytes) -> bytes:
    if hashlib.sha256(data).hexdigest() != STOCK_SHA256:
        raise ValueError('Unexpected classes.bed; refusing to patch')
    return data + PATCH
