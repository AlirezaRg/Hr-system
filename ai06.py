import asyncio, websockets, json

async def run():
    uri = "ws://127.0.0.1:8080/ws"

    async with websockets.connect(uri) as ws:
        print("AI06 connected")

        while True:
            msg = await ws.recv()
            print("FROM SERVER:", msg)

            await ws.send(json.dumps({
                "device":"AI06",
                "status":True
            }))

asyncio.run(run())