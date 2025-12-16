import boto3
from typing import Optional

from botocore.config import Config

from tools.config import RetrieveGenerateConfig
from tools.generate_metadata_filter import generate_metadata_filter


def ret_and_gen(prompt_question: str,
                knowledge_base_id: str,
                model_arn: str,
                region: str = RetrieveGenerateConfig.REGION,
                number_of_results: Optional[int] = None,
                metadata_filter: Optional[dict] = None) -> dict:
    """
    使用 RetrieveAndGenerate API：從知識庫檢索，再生成簽呈草稿。
    回傳 dict，包含生成文本與引用來源。
    """
    client = boto3.client(
        "bedrock-agent-runtime",
        region_name=region,
        config=Config(
            connect_timeout=300,
            read_timeout=300,
            retries={"max_attempts": 2}
        )
    )

    # 準備輸入 prompt
    input_payload = {"text": prompt_question}

    # 設定檢索 + 生成流程
    filter_to_use = metadata_filter if metadata_filter is not None else generate_metadata_filter(prompt_question)

    #if filter_to_use is None:
    #    return {"output": {"text": "我沒有相關知識，無法回答"}}

    retrieve_and_gen_config = RetrieveGenerateConfig.retrieve_and_gen_config(
        knowledge_base_id=knowledge_base_id,
        model_arn=model_arn,
        number_of_results=number_of_results,
        metadata_filter=filter_to_use,
    )

    response = client.retrieve_and_generate(
        input=input_payload,
        retrieveAndGenerateConfiguration=retrieve_and_gen_config
    )

    return response
