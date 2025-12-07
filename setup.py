"""Setup script for the program analysis homework."""

from setuptools import find_packages, setup

setup(
    name="program-analysis-hw5",
    version="1.0.0",
    description="Python implementation of dataflow analysis homework 5",
    packages=find_packages(),
    install_requires=[
        "lark>=1.1.0",
        "pytest>=7.0.0",
        "pytest-cov>=4.0.0",
        "typing-extensions>=4.0.0",
        "z3-solver>=4.8.0",
    ],
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "analyze=bin.analyze:main",
            "interpret=bin.interpret:main",
        ],
    },
)

