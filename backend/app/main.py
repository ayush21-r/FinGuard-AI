from contextlib import asynccontextmanager
import time
import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, Depends, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from jose import JWTError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import engine, get_db, Base, ping_database
from app.core.deps import get_current_user
from app.models.transaction import Transaction           # noqa: F401 — registers model
from app.models.user import User                         # noqa: F401 — registers model
from app.schemas.user import UserCreate, UserLogin, UserResponse, TokenResponse
from app.schemas.transaction import TransactionResponse
from app.services.transaction import save_transaction, get_all_transactions, block_transaction
from app.services.user import create_user, get_user_by_email, authenticate_user
from app.core.security import create_access_token
from app.services.simulator import simulator


logger = logging.getLogger(__name__)


# ── Startup ────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.start_time = time.monotonic()
    app.state.db_ready = False

    try:
        Base.metadata.create_all(bind=engine)
        db_ready, error_message = ping_database(retries=3)
        app.state.db_ready = db_ready
        if db_ready:
            logger.info("Database connection successful and tables are ready.")
            print("[DB] Database connection successful and tables are ready.")
        else:
            logger.error("Database available check failed during startup: %s", error_message)
            print(f"[DB] Startup check failed: {error_message}")
    except SQLAlchemyError as exc:
        logger.exception("Database initialization failed, continuing in degraded mode")
        print(f"[DB] Database initialization failed, continuing in degraded mode: {exc}")
        app.state.db_ready = False
    except Exception as exc:
        logger.exception("Unexpected startup failure, continuing in degraded mode")
        print(f"[DB] Unexpected startup issue, continuing in degraded mode: {exc}")
        app.state.db_ready = False

    try:
        yield
    finally:
        simulator.stop()


# ── App ────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="FinGuard AI",
    description="Financial Guardian AI Backend",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = uuid4().hex[:8]
    start = time.monotonic()
    try:
        response = await call_next(request)
        duration = time.monotonic() - start
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "%s %s -> %s in %.3fs request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration,
            request_id,
        )
        return response
    except Exception:
        duration = time.monotonic() - start
        logger.exception(
            "%s %s failed in %.3fs request_id=%s",
            request.method,
            request.url.path,
            duration,
            request_id,
        )
        raise


def _error_payload(code: str, message: str, *, details: dict | list | str | None = None):
    payload = {"status": "error", "error": {"code": code, "message": message}}
    if details is not None:
        payload["error"]["details"] = details
    return payload


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning("HTTP error on %s %s: %s", request.method, request.url.path, exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload("http_error", str(exc.detail)),
        headers=exc.headers or None,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning("Validation error on %s %s: %s", request.method, request.url.path, exc.errors())
    return JSONResponse(
        status_code=422,
        content=_error_payload("validation_error", "Invalid request data", details=exc.errors()),
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.exception("Database error on %s %s", request.method, request.url.path)
    app.state.db_ready = False
    return JSONResponse(
        status_code=503,
        content=_error_payload("database_unavailable", "Database temporarily unavailable"),
    )


@app.exception_handler(JWTError)
async def jwt_exception_handler(request: Request, exc: JWTError):
    logger.warning("JWT error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=401,
        content=_error_payload("invalid_token", "Invalid or expired token"),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content=_error_payload("internal_error", "Something went wrong on the server"),
    )


# ── Schemas ────────────────────────────────────────────────────────────────────

class TransactionInput(BaseModel):
    amount: float = Field(..., gt=0, description="Transaction amount in USD")
    time: float   = Field(..., ge=0, le=23, description="Hour of day (0-23)")

    model_config = {"extra": "forbid"}


class TestTransactionInput(BaseModel):
    amount: float = Field(123.45, gt=0, description="Sample transaction amount in USD")
    time: float = Field(12.0, ge=0, le=23, description="Sample hour of day (0-23)")

    model_config = {"extra": "forbid"}


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
async def health_check():
    uptime_seconds = round(time.monotonic() - getattr(app.state, "start_time", time.monotonic()), 2)
    return {
        "status": "ok" if getattr(app.state, "db_ready", False) else "degraded",
        "service": "FinGuard AI Backend",
        "uptime_seconds": uptime_seconds,
        "db_ready": bool(getattr(app.state, "db_ready", False)),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health", tags=["Health"])
async def detailed_health_check():
    uptime_seconds = round(time.monotonic() - getattr(app.state, "start_time", time.monotonic()), 2)
    return {
        "status": "ok" if getattr(app.state, "db_ready", False) else "degraded",
        "uptime_seconds": uptime_seconds,
        "db_ready": bool(getattr(app.state, "db_ready", False)),
        "simulator_running": simulator.is_running(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/db-health", tags=["Health"])
async def database_health_check():
    reachable, error_message = ping_database(retries=2)
    app.state.db_ready = reachable
    return {
        "status": "healthy" if reachable else "unhealthy",
        "db_ready": reachable,
        "error": error_message,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/register", response_model=UserResponse, status_code=201, tags=["Auth"])
async def register(user_in: UserCreate, db: Session = Depends(get_db)):
    try:
        existing_user = get_user_by_email(db, user_in.email)
        if existing_user is not None:
            raise HTTPException(status_code=400, detail="Email already registered")

        user = create_user(db, user_in.email, user_in.password)
        logger.info("Registered new user email=%s", user.email)
        return user
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        logger.exception("Database error during registration")
        raise HTTPException(status_code=503, detail="Database temporarily unavailable during registration") from exc
    except Exception as exc:
        logger.exception("Unexpected registration failure")
        raise HTTPException(status_code=500, detail="Registration failed") from exc


@app.post("/login", response_model=TokenResponse, tags=["Auth"])
async def login(credentials: UserLogin, db: Session = Depends(get_db)):
    try:
        user = authenticate_user(db, credentials.email, credentials.password)
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid email or password")

        access_token = create_access_token({"sub": user.email})
        logger.info("User login successful email=%s", user.email)
        return TokenResponse(access_token=access_token)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        logger.exception("Database error during login")
        raise HTTPException(status_code=503, detail="Database temporarily unavailable during login") from exc
    except Exception as exc:
        logger.exception("Unexpected login failure")
        raise HTTPException(status_code=500, detail="Login failed") from exc


@app.post("/test-db", response_model=TransactionResponse, tags=["Health"])
async def test_db(db: Session = Depends(get_db), payload: TestTransactionInput | None = None):
    """Insert a sample transaction to verify PostgreSQL/Supabase connectivity."""
    sample = payload or TestTransactionInput()

    try:
        record = Transaction(
            amount=sample.amount,
            time=sample.time,
            prediction="NORMAL",
            risk_score=0.0,
            status="ACTIVE",
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        logger.info("/test-db inserted transaction id=%s", record.id)
        print(f"[DB] /test-db inserted transaction id={record.id}")
        return record
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("/test-db database operation failed")
        print(f"[DB] /test-db failed: {exc}")
        raise HTTPException(status_code=500, detail="Database connection or insert failed") from exc
    except Exception as exc:
        logger.exception("/test-db unexpected failure")
        raise HTTPException(status_code=500, detail="Database test failed") from exc


@app.post("/predict", tags=["Fraud Detection"])
async def predict(transaction: TransactionInput, db: Session = Depends(get_db)):
    """Predict whether a transaction is fraudulent and store the result."""
    from ml.predict import predict_fraud

    try:
        result = predict_fraud(
            amount=transaction.amount,
            time=transaction.time,
        )
        try:
            save_transaction(
                db=db,
                amount=transaction.amount,
                time=transaction.time,
                prediction=result["prediction"],
                risk_score=result["risk_score"],
            )
        except SQLAlchemyError as exc:
            logger.exception("Prediction stored failed; returning prediction anyway")
            db.rollback()
            return {
                **result,
                "stored": False,
                "warning": "Prediction was generated but could not be saved because the database is unavailable.",
            }

        return {**result, "stored": True}
    except HTTPException:
        raise
    except RuntimeError as exc:
        logger.exception("Prediction failed because ML artifacts are unavailable")
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected prediction failure")
        raise HTTPException(status_code=500, detail="Prediction failed") from exc


@app.get("/transactions", response_model=list[TransactionResponse], tags=["History"])
async def get_transactions(
    db: Session = Depends(get_db),
):
    """Return all stored transactions, most recent first."""
    try:
        return get_all_transactions(db)
    except SQLAlchemyError as exc:
        logger.exception("Failed to load transactions")
        raise HTTPException(status_code=503, detail="Database temporarily unavailable") from exc
    except Exception as exc:
        logger.exception("Unexpected transaction history failure")
        raise HTTPException(status_code=500, detail="Could not load transactions") from exc


@app.patch("/transactions/{transaction_id}/block", response_model=TransactionResponse, tags=["Actions"])
async def block_transaction_endpoint(transaction_id: int, db: Session = Depends(get_db)):
    """Block a fraudulent transaction by ID."""
    try:
        record = block_transaction(db, transaction_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"Transaction {transaction_id} not found")
        return record
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        logger.exception("Failed to block transaction id=%s", transaction_id)
        raise HTTPException(status_code=503, detail="Database temporarily unavailable") from exc
    except Exception as exc:
        logger.exception("Unexpected block transaction failure id=%s", transaction_id)
        raise HTTPException(status_code=500, detail="Could not block transaction") from exc


@app.post("/simulator/start", tags=["Simulator"])
async def start_simulator():
    try:
        started = simulator.start()
        return {
            "running": simulator.is_running(),
            "message": "Simulator started" if started else "Simulator already running",
        }
    except Exception as exc:
        logger.exception("Failed to start simulator")
        raise HTTPException(status_code=500, detail="Could not start simulator") from exc


@app.post("/simulator/stop", tags=["Simulator"])
async def stop_simulator():
    try:
        stopped = simulator.stop()
        return {
            "running": simulator.is_running(),
            "message": "Simulator stopped" if stopped else "Simulator already stopped",
        }
    except Exception as exc:
        logger.exception("Failed to stop simulator")
        raise HTTPException(status_code=500, detail="Could not stop simulator") from exc
