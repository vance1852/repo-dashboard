from setuptools import setup, find_packages

setup(
    name="logtool",
    version="1.0.0",
    packages=find_packages(),
    entry_points={
        "console_scripts": [
            "logtool=logtool.cli:main",
        ],
    },
    python_requires=">=3.8",
)
