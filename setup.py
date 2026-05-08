from setuptools import setup, find_packages

setup(
    name="logtool",
    version="0.1.0",
    description="日志聚合分析 CLI 工具",
    author="LogTool Team",
    packages=find_packages(),
    install_requires=[
        "click>=8.1.0",
        "rich>=13.0.0",
        "python-dateutil>=2.8.0",
    ],
    entry_points={
        "console_scripts": [
            "logtool=logtool.cli:main",
        ],
    },
    python_requires=">=3.8",
)
