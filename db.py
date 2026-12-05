
import os

from sqlalchemy import create_engine, URL
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=os.environ["TIDB_USERNAME"],
    password=os.environ["TIDB_PASSWORD"],
    host=os.environ["TIDB_HOST"],
    port=int(os.environ.get("TIDB_PORT", "4000")),
    database=os.environ.get("TIDB_DATABASE", "test")
)

CA_CERT_PATH = os.environ["TIDB_CA_PATH"]

engine = create_engine(
    DATABASE_URL,
    connect_args={
        "ssl": {
            "ca": CA_CERT_PATH
        }
    },
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
