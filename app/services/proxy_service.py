import httpx

async def forward_request(request):
    async with httpx.AsyncClient() as client:
        r = await client.get("http://example.com")  # replace with dynamic target
        return {"status": r.status_code, "content": r.text}

async def forward_post_request(request):
    json_data = await request.json()
    async with httpx.AsyncClient() as client:
        r = await client.post("http://example.com", json=json_data)
        return {"status": r.status_code, "content": r.text}
