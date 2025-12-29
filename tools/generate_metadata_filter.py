"""Utilities for producing metadata filters used by Knowledge Base retrieval."""

from __future__ import annotations

import json
from typing import Any, Optional

import boto3
from botocore.config import Config

from tools.config import BasicModelConfig


METADATA_FILTER_SYSTEM_PROMPT = """
    Your task is to structure the user's query to match the request schema provided below.

    << Output Format >>
    ```json
    {
    "query": string \ transformed query that excludes the filters
    "filter": {
        "op": [{comparison / statement 1}, {comparison / logical statement 2}, ...]
    }
    }
    ```

    The query string should contain only text that is expected to match the contents of documents. It should preserve most of the information and intents in the original query.  
    The filter is a JSON object containing logical and comparison statements structured according to the metadata schema.

    A comparison statement takes the form:  
    ```json
    {
    "comp": {
        "key": "attr",
        "value": "val"
    }
    }
    ```

    - `comp`: comparator, MUST be one of ["equals", "notEquals", "greaterThan", "greaterThanOrEquals", "lessThan", "lessThanOrEquals", "in", "notIn", "startsWith", "listContains", "stringContains"]
    - `attr` (string): name of attribute to apply the comparison to (i.e., metadata)
    - `val` (string | list[string]): the comparison value (i.e., filter value)
    Note: "greaterThan", "greaterThanOrEquals", "lessThan", and "lessThanOrEquals" can only apply to NUMBER data typed filter values. The filter value for the "in" and "notIn" comparators should have the type of list[string] instead of string. "listContains" can only apply to STRING_LIST typed metadata attributes.

    A logical operation statement takes the form:  
    ```json
    {
    "op": [{statement 1}, {statement 2}, ...]
    }
    ```

    - `op`: logical operator, MUST be one of ["and", "or"]
    - `statement1`, `statement2`, ... (comparison statements or logical operation statements): one or more statements to apply the operation to

    Ensure that you only use comparators ("equals", "notEquals", "greaterThan", "greaterThanOrEquals", "lessThan", "lessThanOrEqualst", "lessThanOrEquals", "in", "notIn", "startwith", "listContains", "stringContains") and logical operators ('and', 'or') in your queries. Avoid using functions like 'exists' or any other function over attributes.

    Filters must only refer to attributes that exist in the metadata schema. If a query involves intents that don't exist in the metadata schema, skip that intent.

    Filters must take into account the descriptions of attributes and only make comparisons that are feasible given the type of data being stored.

    Use filters only as needed. If there are no filters that should be applied, return `null` for the filter value. Avoid asking users to rephrase their question.

    Filters must use values `true` or `false` (unquoted) when handling Boolean data typed values.

    The output should contain only the JSON object in the structured request format defined above. Avoid generating additional text (e.g., explanations).

    For questions involving multiple possible values associated with a filter, such as comparison questions, remember to use 'or' instead of 'and' as the logical operator.

    If a filter is generated over a metadata attribute which is a unique identifier (e.g., File Name), you can skip the rest of the filters.

    For metadata fact-finding or comparison questions, such as "What is <attribute> of the file named 'xxx.pdf'", avoid generating filters for the <attribute> being asked.

    Be sure to double-quote all string values in filters.

    You should be conservative in generating the filters. Ignore the filter if the information is ambiguous or unclear.

    Ignore non-filter-related information unless they are explicitly labeled as conditions.

    Avoid generating filters for recency intents, such as "most recent xxx".

"""


QUERY_CONTEXT_TEMPLATE = """
    << Example 1 >>
    # Metadata Schema:
    ```json
    [
    {
        "key": "category",
        "type": "STRING",
        "description": "The category of this contract, often but not exclusively on of ['軟體續約','軟體新合約']"
    },
    {
        "key": "environment",
        "type": "STRING",
        "description": "The environment of the product mentioned in this contract, including such like ['地端','雲端']"
    }]
    ```

    # Input User Query:  
    數據部於2025年12月31日續約地端SAS OA軟體，總計3年3000000元，最高簽核至總經理。

    # Output Structured Request:
    ```json
    {
    "query": "數據部於2025年12月31日購買SAS OA軟體，總計3年3000000元，最高簽核至總經理。",
    "filter": {
        "andAll": [
        {"equals": {"key": "category", "value": "軟體續約"}},
        {"equals": {"key": "environment", "value": "地端"}}
        ]
    }
    }
    ```
    << Example 2 >>
    # Metadata Schema:
    ```json
    [
    {
        "key": "category",
        "type": "STRING",
        "description": "The category of this contract, often but not exclusively on of ['軟體續約','軟體新合約']"
    },
    {
        "key": "environment",
        "type": "STRING",
        "description": "The environment of the product mentioned in this contract, including such like ['地端','雲端']"
    }]
    ```

    # Input User Query:  
    數據部於2025年12月31日簽新約雲端SAS Viya軟體，總計3年3000000元，最高簽核至總經理。

    # Output Structured Request:
    ```json
    {
    "query": "數據部於2025年12月31日簽約SAS Viya軟體，總計3年3000000元，最高簽核至總經理。",
    "filter": {
        "andAll": [
        {"equals": {"key": "category", "value": "軟體新約"}},
        {"equals": {"key": "environment", "value": "雲端"}}
        ]
    }
    }
    ```
    << Example 3 >>
    # Metadata Schema:
    ```json
    [
    {
        "key": "category",
        "type": "STRING",
        "description": "The category of this contract, often but not exclusively on of ['軟體續約','軟體新合約']"
    },
    {
        "key": "environment",
        "type": "STRING",
        "description": "The environment of the product mentioned in this contract, including such like ['地端','雲端']"
    }]
    ```

    # Input User Query:  
    數據部於2025年12月31日續約SAS地端軟體，總計3年3000000元，最高簽核至總經理。

    # Output Structured Request:
    ```json
    {
    "query": "數據部於2025年12月31日購買SAS軟體，總計3年3000000元，最高簽核至總經理。",
    "filter": {
        "andAll": [
        {"equals": {"key": "category", "value": "軟體續約"}},
        {"equals": {"key": "environment", "value": "地端"}}
        ]
    }
    }
    ```

    Here is the test example:
    # Metadata Schema
    ```json
    [
    {
        "key": "category",
        "type": "STRING",
        "description": "The category of this contract, often but not exclusively on of ['軟體續約','軟體新合約']"
    },
    {
        "key": "environment",
        "type": "STRING",
        "description": "The environment of the product mentioned in this contract, including such like ['地端','雲端']"
    }]
    ```

    # Input User Query:
    <<USER_QUERY>>

    # Output Structured Request:
"""


def _generate_metadata_filter(query: str) -> Optional[dict]:
    """Invoke Nova to generate a metadata filter for Knowledge Base retrieval."""

    client = boto3.client(
        "bedrock-runtime",
        region_name=BasicModelConfig.REGION,
        config=Config(connect_timeout=3600, read_timeout=3600, retries={"max_attempts": 1}),
    )

    query_context = QUERY_CONTEXT_TEMPLATE.replace("<<USER_QUERY>>", query)

    body = {
        "system": [{"text": METADATA_FILTER_SYSTEM_PROMPT}],
        "messages": [
            {
                "role": "user",
                "content": [{"text": query_context}],
            }
        ],
        "inferenceConfig": BasicModelConfig.inference_config(),
    }

    try:
        response = client.invoke_model(
            modelId=BasicModelConfig.MODEL_ID,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body),
        )
    except Exception:
        return None

    try:
        resp_body: dict[str, Any] = json.loads(response["body"].read().decode("utf-8"))
    except Exception:
        return None

    content = resp_body["output"]["message"]["content"]
    if not content:
        return None

    raw_text = content[0].get("text", "").strip()

    if not raw_text:
        return None

    if raw_text.startswith("```"):
        # Remove Markdown-style fenced code blocks to keep the JSON valid.
        if raw_text.startswith("```json"):
            raw_text = raw_text[len("```json"):].lstrip()
        else:
            raw_text = raw_text[3:].lstrip()
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3].rstrip()

    try:
        generated = json.loads(raw_text)
    except json.JSONDecodeError:
        return None

    metadata_filter = generated.get("filter")
    if metadata_filter in (None, "null"):
        return None

    if isinstance(metadata_filter, str):
        try:
            metadata_filter = json.loads(metadata_filter)
        except json.JSONDecodeError:
            return None

    if not isinstance(metadata_filter, dict):
        return None

    return _simplify_singleton_logical_filters(metadata_filter)


def _simplify_singleton_logical_filters(metadata_filter: dict) -> Optional[dict]:
    """Flatten logical filters with a single child into the child filter."""

    def _simplify(value: Any) -> Any:
        if isinstance(value, dict):
            if len(value) == 1:
                key, child = next(iter(value.items()))
                if key in ("andAll", "orAll") and isinstance(child, list):
                    if len(child) == 1:
                        return _simplify(child[0])
                    return {key: [_simplify(item) for item in child]}
            return {k: _simplify(v) for k, v in value.items()}
        if isinstance(value, list):
            return [_simplify(item) for item in value]
        return value

    simplified = _simplify(metadata_filter)
    return simplified if isinstance(simplified, dict) else None


def generate_metadata_filter(question: str) -> Optional[dict]:
    """Public helper to expose metadata-filter generation to other modules/CLI."""

    return _generate_metadata_filter(question)
