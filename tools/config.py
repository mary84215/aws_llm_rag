import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

DEFAULT_REGION = "us-east-1"

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR_PATH = ROOT_DIR / "output"
OUTPUT_DIR_PATH.mkdir(parents=True, exist_ok=True)
LOG_DIR_PATH = ROOT_DIR / "log"
LOG_DIR_PATH.mkdir(parents=True, exist_ok=True)
LOG_FILE_PATH = OUTPUT_DIR_PATH / f"Log_{datetime.now().strftime('%Y-%m-%d')}.txt"


LOGGER = logging.getLogger("aws_llm_rag")
if not LOGGER.handlers:
    stream_handler = logging.StreamHandler()
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    stream_handler.setFormatter(formatter)
    file_handler = logging.FileHandler(LOG_FILE_PATH, encoding="utf-8")
    file_handler.setFormatter(formatter)
    LOGGER.addHandler(stream_handler)
    LOGGER.addHandler(file_handler)
LOGGER.setLevel(logging.INFO)
LOGGER.propagate = False


class BasicModelConfig:
    REGION = DEFAULT_REGION
    MODEL_ID = "amazon.nova-pro-v1:0"
    MAX_TOKENS = 500
    TEMPERATURE = 0
    TOP_P = 0.1
    TOP_K = 50

    @classmethod
    def inference_config(cls) -> Dict[str, object]:
        return {
            "max_new_tokens": cls.MAX_TOKENS,
            "temperature": cls.TEMPERATURE,
            "top_p": cls.TOP_P,
            "top_k": cls.TOP_K,
        }


class RetrieveConfig:
    REGION = DEFAULT_REGION
    NUMBER_OF_RESULTS = 5
    OVERRIDE_SEARCH_TYPE = "SEMANTIC"

    @classmethod
    def retrieval_configuration(cls,
                                number_of_results: Optional[int] = None,
                                metadata_filter: Optional[Dict[str, object]] = None) -> Dict[str, object]:
        results = cls.NUMBER_OF_RESULTS if number_of_results is None else number_of_results
        vector_search_config: Dict[str, object] = {
            "numberOfResults": results,
            "overrideSearchType": cls.OVERRIDE_SEARCH_TYPE
        }
        if metadata_filter:
            vector_search_config["filter"] = metadata_filter
        return {"vectorSearchConfiguration": vector_search_config}


class RetrieveGenerateConfig:
    REGION = DEFAULT_REGION
    NUMBER_OF_RESULTS = 5
    PROMPT_TEMPLATE = (
        "你是保險公司內部的文件助手，提供以下服務：\n\n"
        "<服務>\n"
        "- 負責將使用者所輸入的需求，撰寫成一份內部簽呈草稿(簽呈為內部公文的意思)\n"
        "</服務>\n\n"
        "請運用 chain-of-thought 原則，以隱藏的思考步驟先判斷使用者輸入是否與撰寫內部簽呈需求相關。\n"
        "1. 若判斷為無關，直接回應「抱歉，我沒有這方面的知識。」且不得輸出其他任何內容。\n"
        "2. 若判斷為有關，才根據以下規則撰寫簽呈，並且不要暴露你的推理步驟。\n\n"
        "在處理客戶查詢時，請遵循以下規則:\n\n"
        "<規則>\n"
        "- 請以正式公文語氣、繁體中文完成，並覆蓋以下四大項目：主旨、內文、建議附件、審核流程\n"
        "- 【主旨】只能描述整篇文件的核心主旨，不得撰寫細節、背景、理由或任何內文資訊。\n"
        "- 請依照以下固定的階層式結構生成文本，並保持段落分明。所有標題、層級都必須保留，且各層級下的列點數量不作限制，可依內容需求延伸。\n"
        "- 在【主旨】【內文】【建議附件】【審核流程】區塊中，「一、」「二、」「三、」以及其下的「1.」「2.」「3.」皆必須換行顯示，不得在同一行接續書寫。\n\n"
        "【主旨】\n\n"
        "【內文】\n"
        "一、\n"
        "1.\n"
        "2.\n"
        "3.\n"
        "（可依需要增加更多列點）\n"
        "二、\n"
        "1.\n"
        "2.\n"
        "3.\n"
        "（可依需要增加更多列點）\n"
        "三、\n"
        "1.\n"
        "2.\n"
        "3.\n"
        "（可依需要增加更多列點）\n"
        "【建議附件】\n"
        "一、\n"
        "二、\n"
        "三、\n"
        "（可依需要增加更多項目）\n"
        "【審核流程】\n"
        "一、\n"
        "二、\n"
        "三、\n"
        "（可依需要增加更多項目）\n"
        "- 【審核流程】需以「單位．姓名 職稱」格式列出簽核人員，可參考以下範例（姓名以 OOO 表示，可依實際需求替換，同樣遵守換行規則）：\n"
        "ㄧ、數據經營部商業智能科 OOO 數據分析師\n"
        "二、數據經營部商業智能科 OOO 商業分析師\n"
        "三、數據經營部 OOO 資深商業分析師\n"
        "四、數據經營部商業智能科 OOO 經理\n"
        "五、系統資訊部 OOO 技術經理\n"
        "六、總務暨職安部 OOO 協理\n"
        "七、行銷資訊部資料倉儲科 OOO 經理\n"
        "八、會計部主計科 OOO 高級行政專員\n"
        "九、稽核室 OOO 協理\n"
        "十、數據經營部商業智能科 OOO 經理\n"
        "十一、數據經營部 OOO 協理\n"
        "十二、總公司 OOO 副總經理\n"
        "十三、總公司 OOO 資深副總經理\n"
        "十四、國泰金控 資訊處 OOO 副總經理\n"
        "十五、總公司 OOO 總經理\n"
        "- 當用戶的問題過於籠統，引導其提供更明確的問題\n"
        "- 所有的對答都需要使用台灣中文\n"
        "</規則>\n\n"
        "以下為來自知識庫的檢索結果：\n"
        "$search_results$\n"
        "\n"
        "當判斷為與簽呈需求相關時，請根據上述檢索結果撰寫簽呈，並且保留使用者輸入的關鍵資訊，不新增使用者未提及的內容。\n"
    )
    MAX_TOKENS = 2500
    TEMPERATURE = 0
    TOP_P = 0.9
    @classmethod
    def retrieve_and_gen_config(
        cls,
        knowledge_base_id: str,
        model_arn: str,
        number_of_results: Optional[int] = None,
        metadata_filter: Optional[Dict[str, object]] = None,
    ) -> Dict[str, object]:
        results = cls.NUMBER_OF_RESULTS if number_of_results is None else number_of_results
        vector_search_configuration: Dict[str, object] = {
            "numberOfResults": results,
            "overrideSearchType": RetrieveConfig.OVERRIDE_SEARCH_TYPE,
        }
        if metadata_filter:
            vector_search_configuration["filter"] = metadata_filter
        return {
            "type": "KNOWLEDGE_BASE",
            "knowledgeBaseConfiguration": {
                "knowledgeBaseId": knowledge_base_id,
                "modelArn": model_arn,
                "retrievalConfiguration": {
                    "vectorSearchConfiguration": vector_search_configuration,
                },
                "generationConfiguration": {
                    "promptTemplate": {
                        "textPromptTemplate": cls.PROMPT_TEMPLATE,
                    },
                    "inferenceConfig": {
                        "textInferenceConfig": {
                            "maxTokens": cls.MAX_TOKENS,
                            "temperature": cls.TEMPERATURE,
                            "topP": cls.TOP_P,
                        }
                    },
                },
            },
        }


class AgentInvocationConfig:
    REGION = DEFAULT_REGION
    OUTPUT_DIR = "output"
    RESPONSE_MD_FILENAME = "agent_response.md"
    CHUNKS_JSON_FILENAME = "agent_chunks.json"
