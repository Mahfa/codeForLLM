from setuptools import setup, find_packages

setup(
    name="codeForLLM",
    version="1.7.0",
    packages=find_packages(),
    install_requires=[
        "pathspec", # Added to parse .gitignore files
    ],
    entry_points={
        "console_scripts": [
            "codeForLLM = codeForLLM.main:main",
        ],
    },
)