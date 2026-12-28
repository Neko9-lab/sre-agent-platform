from src.llm_gateway import LLMGateway


def main():
    gw = LLMGateway()

    resp = gw.complete(
        role="router",
        messages=[{"role": "user", "content": "只回复两个字：联通"}],
    )
    print("正常调用结果:", resp.choices[0].message.content)


if __name__ == "__main__":
    main()
