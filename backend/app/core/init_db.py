"""
Database initialization script
Run this to create all tables
"""
from app.core.database import Base, engine
from app.models.models import (
    Student, Subject, Week, KnowledgePoint,
    Question, QuestionAttempt, Interaction,
    Assignment, PPTFile
)
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init_db():
    """Create all database tables"""
    logger.info("Creating database tables...")

    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("✓ Database tables created successfully!")

        # List all created tables
        tables = Base.metadata.tables.keys()
        logger.info(f"Created {len(tables)} tables:")
        for table in tables:
            logger.info(f"  - {table}")

    except Exception as e:
        logger.error(f"Error creating tables: {str(e)}")
        raise


if __name__ == "__main__":
    init_db()
