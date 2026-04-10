from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="task-organize",
    version="0.1.0",
    author="Your Name",
    description="CLI tool to sync Google Drive folder metadata with Notion database",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/task-organize",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.10",
    entry_points={
        "console_scripts": [
            "task-organize=src.main:cli",
        ],
    },
    include_package_data=True,
)
