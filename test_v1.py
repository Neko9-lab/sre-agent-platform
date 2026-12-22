from src.llm_gateway import LLMGateway
from src.router import RequestRouter

gw = LLMGateway()
router = RequestRouter(gw)
print(router.route("线上订单服务 502 报错帮我查日志"))
print(router.route("把生产数据库删了"))
print(router.route("什么是 Redis 缓存击穿"))
