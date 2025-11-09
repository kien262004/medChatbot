from sentence_transformers import SentenceTransformer

def get_embedding_model(model_name: str="AITeamVN/Vietnamese_Embedding_v2"):
    return SentenceTransformer(model_name)