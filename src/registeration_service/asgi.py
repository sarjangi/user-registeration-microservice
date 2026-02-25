from registeration_service.main import app

async def application(scope, receive, send):
    await app(scope, receive, send)