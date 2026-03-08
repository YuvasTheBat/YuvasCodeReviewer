
import os

from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()


AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_BASE")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
AZURE_OPENAI_VERSION = os.getenv("AZURE_OPENAI_VERSION")
AZURE_EMBEDDING_MODEL = os.getenv("EMBEDDING_DEPOYMENT")


def azure_llm_client():
    llm_client = AzureOpenAI(
        api_key=AZURE_OPENAI_API_KEY,
        api_version=AZURE_OPENAI_VERSION,
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        azure_deployment=AZURE_OPENAI_DEPLOYMENT,
    )
    return llm_client

print(AZURE_OPENAI_ENDPOINT)
print(AZURE_OPENAI_DEPLOYMENT)
print(AZURE_OPENAI_VERSION) 

call =  azure_llm_client()
print(call)