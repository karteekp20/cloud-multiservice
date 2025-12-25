from setuptools import setup, find_packages

setup(
    name="cloud-shared-lib",
    version="0.1.0",
    description="Shared library for cloud microservices",
    package_dir={"": "src"},
    packages=find_packages("src"),
    python_requires=">=3.9",
    install_requires=[
        "pydantic>=2.5.0",
    ],
)
