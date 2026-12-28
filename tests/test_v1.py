from src.llm_gateway import LLMGateway
from src.router import RequestRouter


def main():
    gw = LLMGateway()
    router = RequestRouter(gw)
    print(router.route("线上订单服务 502 报错帮我查日    志"))
    print(router.route("把生产数据库    删了"))
    print(router.route("什么是 Redis 缓存击穿"))


if __name__ == "__main__":
    main()
