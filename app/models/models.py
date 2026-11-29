from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime, timezone
Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    company_name = Column(String(150), nullable=True)
    role = Column(String(20), default="client", nullable=False)  # 'admin' o 'client'
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    keywords = relationship("Keyword", back_populates="owner", cascade="all, delete-orphan")


class Keyword(Base):
    __tablename__ = "keywords"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    term = Column(String(120), nullable=False, index=True)
    level = Column(String(20), default="Alta", nullable=False)       # 'Crítica', 'Alta', 'Media'
    category = Column(String(50), default="Marca", nullable=False)   # 'Marca', 'Competencia', 'Sector'
    is_active = Column(Boolean, default=True)

    owner = relationship("User", back_populates="keywords")
    matches = relationship("MentionMatch", back_populates="keyword", cascade="all, delete-orphan")


class Mention(Base):
    __tablename__ = "mentions"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(Text, unique=True, nullable=False)
    channel_type = Column(String(30), nullable=False, index=True)    # 'PRENSA', 'TV', 'SOCIAL', 'ADS'
    source_name = Column(String(120), nullable=False, index=True)    # 'ABC Color', 'Telefuturo', 'Instagram', etc.
    title = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    media_url = Column(Text, nullable=True)                          # URL de imagen/video creativo
    sentiment = Column(String(20), default="Neutro")                 # 'Positivo', 'Negativo', 'Neutro'
    published_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    matches = relationship("MentionMatch", back_populates="mention", cascade="all, delete-orphan")
    

class MentionMatch(Base):
    __tablename__ = "mention_matches"

    id = Column(Integer, primary_key=True, index=True)
    mention_id = Column(Integer, ForeignKey("mentions.id", ondelete="CASCADE"), nullable=False, index=True)
    keyword_id = Column(Integer, ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False, index=True)
    matched_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_read = Column(Boolean, default=False, nullable=False)

    mention = relationship("Mention", back_populates="matches")
    keyword = relationship("Keyword", back_populates="matches")

    __table_args__ = (
        UniqueConstraint("mention_id", "keyword_id", name="uq_mention_keyword"),
    )

