from query.router.router import Router

router = Router()

router_result = router.route("Tôi bị đau bụng thì nên dùng thuốc gì?")

if router_result.datasource == "medical_knowledge":
    print("Routed to Medical Knowledge Base")
elif router_result.datasource == "store_database":
    print("Routed to Store Database")