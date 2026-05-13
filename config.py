import getpass
import os

from langchain.chat_models import init_chat_model

MODEL_NAME = "deepseek-chat"
API_KEY_NAME = "DEEPSEEK_API_KEY"

_research_model = None
_generator_model = None
_reviewer_model = None
_knowledge_store = None


def setup_env():
    if API_KEY_NAME not in os.environ:
        os.environ[API_KEY_NAME] = getpass.getpass(f"{API_KEY_NAME}:")


def get_research_model():
    global _research_model
    if _research_model is None:
        _research_model = init_chat_model(MODEL_NAME, temperature=0)
    return _research_model


def get_generator_model():
    global _generator_model
    if _generator_model is None:
        _generator_model = init_chat_model(MODEL_NAME, temperature=0)
    return _generator_model


def get_reviewer_model():
    global _reviewer_model
    if _reviewer_model is None:
        _reviewer_model = init_chat_model(MODEL_NAME, temperature=0)
    return _reviewer_model


def get_knowledge_store(persist_dir: str = "./chroma_db"):
    """Get or create singleton KnowledgeStore instance."""
    from knowledge_store import KnowledgeStore
    global _knowledge_store
    if _knowledge_store is None:
        _knowledge_store = KnowledgeStore(persist_dir)
    return _knowledge_store
