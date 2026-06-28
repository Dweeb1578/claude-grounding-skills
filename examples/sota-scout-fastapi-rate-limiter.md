# SOTA scout — `fastapi rate limiter`

6 ranked repositories. Score is a 0-100 weighted blend of recency, momentum, commit velocity, contributors, release cadence, issue health, security, and buzz (see references/scoring.md). `coverage` = % of signals that had data.

> For each repo below, read the README/architecture excerpt and write a **technique card**: what's novel, how it differs from the obvious approach, and exactly how to adopt it in *our* current task (note whether it's adoptable in isolation or needs a bigger rewrite).

## 1. [laurentS/slowapi](https://github.com/laurentS/slowapi) — score 56.1 · production-ready · ⭐2019
_A rate limiter for Starlette and FastAPI_
`Python · MIT · topics: asgi, fastapi, python, rate-limiter, starlette, uvicorn` · coverage 95%
**Why:** adoption 89 (2019 stars); recency 97 (last push 3d ago); contributors 100 (28 contributors)
**README outline:** SlowApi · Quick start · Installation · Features · Limitations and known issues · Developing and contributing · Credits

```text
# SlowApi

A rate limiting library for Starlette and FastAPI adapted from [flask-limiter](http://github.com/alisaifee/flask-limiter).

This package is used in various production setups, handling millions of requests per month, and seems to behave as expected.
There might be some API changes when changing the code to be fully `async`, but we will notify users via appropriate `semver` version changes.

The documentation is on [read the docs](https://slowapi.readthedocs.io/en/latest/).

# Quick start

## Installation

`slowapi` is available from [pypi](https://pypi.org/project/slowapi/) so you can install it as usual:

```
pip install slowapi
```

# Features

Most feature are coming from FlaskLimiter and the underlying [limits](https://limits.readthedocs.io/).

Supported now:

- Single and multiple `limit` decorator on endpoint functions to apply limits
- redis, memcached and memory backends to track your limits (memory as a fallback)
- support for sync and async HTTP endpoints
- Support for shared limits across a set of routes
- The library aims to support all [currently supported versions](https://devguide.python.org/versions/) of python

# Limitations and known issues

  * The `req
```

## 2. [Tert0/fastapi-framework](https://github.com/Tert0/fastapi-framework) — score 37.5 · unproven · ⭐63
_A FastAPI Framework for things like Database, Redis, Logging, JWT Authentication, Rate Limits and Sessions_
`Python · MIT · topics: async, async-redis, asyncio, backend, database, fastapi` · coverage 100%
**Why:** recency 71 (last push 31d ago); adoption 49 (63 stars); issue_health 98 (4 open issues)
**README outline:** Install · Documentation · Features · License

```text
[](https://github.com/Tert0/fastapi-framework/actions/workflows/codestyle.yaml)
[](https://github.com/psf/black)
[](https://github.com/Tert0/fastapi-framework/actions/workflows/tests.yaml)
[](https://codecov.io/gh/Tert0/fastapi-framework)
[](https://badge.fury.io/py/fastapi-framework)
[](https://pypi.org/project/fastapi-framework)

> [!WARNING]
> This project has not been actively maintained for quite a while. Please consider forking or using an alternative.

A FastAPI Framework for things like `Database`,
`Redis`, `Logging`, `JWT Authentication`, `Rate Limits` and `Sessions` 

# Install

You can install this Library with:

```shell
pip install fastapi-framework
```

# Documentation

For the Documentation click [here](https://tert0.github.io/fastapi-framework)

# Features
- ✅ Database
- ✅ Redis
- ✅ Redis Publish/Subscribe
- ✅ FastAPI JWT
- ❌ FastAPI Permission System (for routes)
- ✅ Rate Limits
- ✅ Config Parser
- ✅ Session System

# License

This Project is Licensed under the [MIT License](https://mit-license.org/)
```

## 3. [MordechaiHadad/rustgate](https://github.com/MordechaiHadad/rustgate) — score 36.9 · unproven · ⭐12
_A rust powered token-aware rate limiter for FastAPI_
`Python · GPL-3.0` · coverage 95%
**Why:** recency 82 (last push 18d ago); issue_health 100 (0 open issues); velocity 42 (2.1 commits/wk (12wk))
**README outline:** POST /models/auto (rate-limited endpoint) · GET /health (baseline, no rate limiting)

```text
Rustgate Backend
=================

Small FastAPI backend that uses a Rust pyo3 extension for AI token-aware rate
limiting backed by Redis.

Summary
-------
This repository contains two parts:
- `bindings/` -- a Rust crate that exposes Python bindings via pyo3/maturin
- `backend/` -- a small FastAPI app that loads the compiled extension and serves
  a few endpoints

The Rust extension uses the axum-rate-limiter crate and OpenAI's tiktoken-rs to
count query tokens. Rate limits are applied per model and per sliding window,
using the query's estimated token count multiplied by a model-specific cost
factor.

Prerequisites
-------------
- Rust toolchain (rustc/cargo)
- Python 3.10+
- uv (the uv dependency manager)
- Redis (running on default port 6379, or configure with RUSTGATE_REDIS_URL)

Quick Start
-----------
1. Ensure uv is installed and available on PATH.

2. Install dependencies and build everything via uv:

   `uv sync`

   "uv sync" installs pinned dependencies from uv.lock and runs the build steps
   for this repository, including building the Rust pyo3 extension and
   installing the local Python package into the environment uv manages.

Run the server
--------------
After `
```

## 4. [long2ice/fastapi-limiter](https://github.com/long2ice/fastapi-limiter) — score 36.1 · solid · ⭐790
_A request rate limiter for fastapi_
`Python · Apache-2.0 · topics: asyncio, fastapi, limiter` · coverage 100%
**Why:** adoption 78 (790 stars); contributors 60 (12 contributors); issue_health 85 (30 open issues)
**README outline:** fastapi-limiter · Introduction · Install · Quick Start · Usage · RateLimiter · identifier · callback

```text
# fastapi-limiter

[](https://pypi.python.org/pypi/fastapi-limiter)
[](https://github.com/long2ice/fastapi-limiter/blob/master/LICENCE)
[](https://github.com/long2ice/fastapi-limiter/actions?query=workflow:pypi)
[](https://github.com/long2ice/fastapi-limiter/actions?query=workflow:ci)

## Introduction

FastAPI-Limiter is a rate limiting tool for [fastapi](https://github.com/tiangolo/fastapi) routes, powered by [pyrate-limiter](https://github.com/vutran1710/PyrateLimiter).

## Install

Just install from pypi

```shell script
> pip install fastapi-limiter
```

## Quick Start

FastAPI-Limiter is simple to use, which just provides a dependency `RateLimiter`. The following example allows `2` requests per `5` seconds on route `/`.

```py
import uvicorn
from fastapi import Depends, FastAPI
from pyrate_limiter import Duration, Limiter, Rate

from fastapi_limiter.depends import RateLimiter

app = FastAPI()

@app.get(
    "/",
    dependencies=[Depends(RateLimiter(limiter=Limiter(Rate(2, Duration.SECOND * 5))))],
)
async def index():
    return {"msg": "Hello World"}

if __name__ == "__main__":
    uvicorn.run("main:app", reload=True)
```

## Usage

### RateLimiter

`RateLimiter` accepts the
```

## 5. [himanshu9209/ratelimiter](https://github.com/himanshu9209/ratelimiter) — score 32.0 · unproven · ⭐7
_Production-ready Python rate limiter — 6 algorithms (including adaptive), 3 backends, decorator & middleware support. Zero dependencies._
`Python · MIT · topics: api, fastapi, flask, middleware, pypi, python` · coverage 95%
**Why:** recency 90 (last push 9d ago); issue_health 100 (0 open issues); adoption 24 (7 stars)
**README outline:** smart-ratelimiter · The problem no static rate limiter solves · How AdaptiveRateLimiter actually works · Quick Start · AdaptiveRateLimiter — full configuration · Every result carries full diagnostic metadata · { · 'layer': 'token_bucket',    <- which layer made the decision

```text
# smart-ratelimiter

  
  
  
  
  
  

  The only Python rate limiter that tightens itself under load — and relaxes when traffic drops.
  A three-layer hybrid algorithm (sliding window + token bucket + global load sensor)
  that adapts its burst cap in real time without any config change or restart.
  Zero dependencies &nbsp;·&nbsp; Six algorithms &nbsp;·&nbsp; Three backends &nbsp;·&nbsp; One consistent API

---

## The problem no static rate limiter solves

Every rate limiter lets you set a number. The problem: **the right number under normal traffic is the wrong number during a spike.**

```
Normal traffic:   50 req/s  →  limit=100/min feels generous, users happy
Traffic spike:   500 req/s  →  limit=100/min gets overwhelmed, OR
                              you set it so low that legitimate traffic suffers
```

You cannot tune your way out of this. The spike you're protecting against and the normal load you want to permit are different situations — a static ceiling is a tradeoff, not a solution.

**`AdaptiveRateLimiter` solves this directly.** Under low load, it offers a generous burst allowance. Under high load, it tightens automatically. When traffic drops, it relaxes again. 
```
**Architecture doc excerpt:**
```text
# Architecture

A deep-dive into how smart-ratelimiter is structured, why certain decisions were made, and where to look when something needs to change.

---

## Layer map

```
┌─────────────────────────────────────────────────────────────┐
│  Public API  (smart_ratelimiter/__init__.py)                 │
│  rate_limit decorator · RateLimitContext · AsyncRateLimiter  │
│  WSGI/ASGI middleware · ObservableRateLimiter                │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│  Algorithms  (smart_ratelimiter/algorithms/)                 │
│                                                             │
│  BaseAlgorithm (abstract)                                   │
│    ├── FixedWindowRateLimiter                               │
│    ├── SlidingWindowRateLimiter                
```

## 6. [awais7012/FastAPI-RateLimiter](https://github.com/awais7012/FastAPI-RateLimiter) — score 30.5 · unproven · ⭐6
_⚡ FastAPI Advanced Rate Limiter is a battle-tested library providing 6 different rate limiting algorithms with support for both in-memory and Redis backends. Perfect for APIs, microservices, and any FastAPI application that needs protection from abuse, overload, or DDoS attacks._
`Python · no-license · topics: ddos-attacks, fastapi, python, rate-limiting, system-design` · coverage 95%
**Why:** recency 99 (last push 1d ago); issue_health 100 (0 open issues); adoption 23 (6 stars)
**README outline:** ⚡ FastAPI Advanced Rate Limiter · 🎯 Key Features · 📚 Table of Contents · 💡 Why Rate Limiting? · ⚡ Quick Start · Initialize rate limiter · Make requests · After 100 requests in 10 seconds, you'll get:

```text
# ⚡ FastAPI Advanced Rate Limiter

  High-performance, production-ready rate limiting for FastAPI applications.

  
  
  
  
  

  
  
  
  

---

**FastAPI Advanced Rate Limiter** is a battle-tested library providing **6 different rate limiting algorithms** with support for both **in-memory** and **Redis** backends. Perfect for APIs, microservices, and any FastAPI application that needs protection from abuse, overload, or DDoS attacks.

---

## 🎯 Key Features

- 🚀 **6 Production-Ready Algorithms** — Token Bucket, Leaky Bucket, Queue-based, Fixed Window, Sliding Window, and Sliding Window Log
- 🔄 **Dual Backend Support** — In-memory (zero dependencies) or Redis (distributed, cluster-friendly)
- 🎚️ **Flexible Scoping** — Global, per-user, or per-IP rate limiting
- 🔒 **Thread-Safe** — Per-key locks and atomic Redis operations
- ⚡ **High Performance** — Benchmarked at 15+ req/s for window-based algorithms
- 📊 **Rich Monitoring** — `get_status()`, `get_wait_time()`, `get_retry_after()` helpers
- 🧪 **Comprehensive Tests** — 12 test scenarios covering all algorithms and backends
- 📚 **FastAPI-Style Docs** — Clear examples and tutorials

---

## 📚 Table of Contents

- [Why Rate Limiting?]
```
