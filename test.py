import json
from datetime import datetime
from pathlib import Path

import tools.rephrase as rf
import tools.retrieve as rt
import tools.retrieve_generate as rg
import tools.invoke_agent as ia
import tools.generate_metadata_filter as gm



if __name__ == "__main__":
    #----------------------rephrase ----------------------
    # prompt = "幫我生成SAS軟體採購簽呈"
    # print("Testing rephrase_question...")
    # print(f"Input : {prompt}")
    # print(f"Output: {rf.rephrase_question(prompt)}")

    #----------------------retrieve and generate ----------------------

    # KB_ID = "JJYFVHJSPA"
    # MODEL_ARN = "arn:aws:bedrock:us-east-1::foundation-model/amazon.nova-pro-v1:0"
    # question = "我是保險公司員工，需要撰寫內部公文(亦即簽呈)請示主管是否可以購買軟體。SAS軟體是三年一約，上次續約是2023年，因此幫我生成2026 SAS OA地端軟體續約簽呈。"
    # #question = "我帥嗎"
    # print("Testing ret_and_gen...")
    # response = rg.ret_and_gen(question, KB_ID, MODEL_ARN, number_of_results = 5)
    # #print(json.dumps(response, indent=2, ensure_ascii=False))

    # output_text = response.get("output", {}).get("text")
    # if output_text:
    #     output_dir = Path("output")
    #     output_dir.mkdir(parents=True, exist_ok=True)
    #     output_path = output_dir / "ret_and_gen.md"
    #     output_path.write_text(output_text, encoding="utf-8")
    #     print(f"Saved generated text to {output_path}")
    # else:
    #     print("No output text found in the response.")

    #----------------------retrieve ----------------------
    # KB_ID = "JJYFVHJSPA"

    # ## 得出chunk
    # question = "今天天氣如何"
    # question = "幫我生成2025 SAS Viya雲端軟體新約簽呈"
    # question = "我是保險公司員工，需要撰寫內部公文(亦即簽呈)請示主管是否可以購買軟體。SAS軟體是三年一約，上次續約是2023年，因此幫我生成2026 SAS OA地端軟體續約簽呈。"
    # print(json.dumps(rt.retrieve_from_kb(question, KB_ID, "us-east-1", number_of_results=5), indent=2, ensure_ascii=False))

    # ## 得出metadata filter 
    #print(gm.generate_metadata_filter("SAS 續約費用核銷:SAS EG 軟體為目前國泰金控同仁主要使用的數據分析工具，不需複雜的程式撰寫，可透過拖拉點選方式操作及流程圖，大幅降低同仁分析之技術門檻。"))
    #print(gm.generate_metadata_filter("今天天氣如何"))
    #print(gm.generate_metadata_filter("幫我生成2025 DataStage地端軟體續約簽呈。"))
    print(gm.generate_metadata_filter("我是保險公司員工，需要撰寫內部公文(亦即簽呈)請示主管是否可以購買軟體。SAS軟體是三年一約，上次續約是2023年，因此幫我生成2026 SAS OA地端軟體續約簽呈。"))

    #---------------------- Agent ----------------------
    # ia.invoke_agent(
    #     prompt="幫我生成2025 SAS地端軟體續約簽呈",
    #     agent_alias_id="NDIZ1PJQFD",
    #     agent_id="ZTMZOI2SYI",
    #     session_id="test_session",
    #     region="us-east-1",
    #     output_markdown_name="agent_output.md",
    #     output_chunk_name="agent_output_chunk.json",
    # )
