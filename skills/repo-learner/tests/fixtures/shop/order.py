def create_order(inventory, quantity):
    """先预留库存，再返回订单；此夹具没有持久化。"""
    inventory.reserve(quantity)
    return {"quantity": quantity, "state": "reserved"}
