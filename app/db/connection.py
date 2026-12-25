import asyncpg
import asyncio
import os
from dotenv import load_dotenv
from fastapi import FastAPI, Request

load_dotenv()

async def create_pool() -> asyncpg.pool.Pool:
    return await asyncpg.create_pool(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        min_size=2,
        max_size=10,
        timeout = 10,
        command_timeout = 30
    )

@asynccontextmanager
async def lifespan(app:FastAPI):
    app.state.db_pool = await create_pool()
    try:
        yield
    finally:
        await app.state.db_pool.close()

async def get_pool(request:Request) -> asyncpg.Pool:
    return request.app.state.db_pool
