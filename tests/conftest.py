import os

os.environ["LLM_OFF"] = "1"  # tests must be repeatable and must not use your free quota
os.environ["EMBED_BACKEND"] = "off"  # tests do not download or load a model
