"""
GitHub 仓库健康度仪表盘 - FastAPI 主应用入口
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints.router import router as api_router


app = FastAPI(
    title="GitHub 仓库健康度仪表盘",
    description="分析 GitHub 仓库的健康度指标，包括 commit 频率、issues 状态和 PR 合并耗时",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(api_router, prefix="/api/v1")


app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/")
async def root():
    """根路由，返回 API 信息"""
    return {
        "message": "GitHub 仓库健康度仪表盘 API",
        "docs": "/docs",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
