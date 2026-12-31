from sqlmodel import Session, create_engine, SQLModel, Field, select

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    location: str | None = None

engine = create_engine("sqlite:///practice.db", echo=True)
SQLModel.metadata.create_all(engine)

with Session(engine) as session:
    session.add(User(name="Govind", location="Surat"))
    session.commit()

    user = session.exec(select(User).where(User.location=="Surat")).all()
    print(user)