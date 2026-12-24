from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


def connect(path):
    engine = create_engine(URL.create("sqlite", database=str(path)),
                           connect_args={"check_same_thread": False, "timeout": 20})

    @event.listens_for(engine, "connect")
    def configure(conn, _):
        conn.isolation_level = None
        conn.execute("PRAGMA foreign_keys=ON")

    @event.listens_for(engine, "begin")
    def begin(conn):
        # Reserve the writer before reading any balance or status.
        write = conn.get_execution_options().get("write", False)
        conn.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")

    return engine


def writer(engine):
    return Session(engine.execution_options(write=True), expire_on_commit=False)

