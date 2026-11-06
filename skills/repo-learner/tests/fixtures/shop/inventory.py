class Inventory:
    """教学用内存库存。"""

    def __init__(self, available):
        self.available = available

    def reserve(self, quantity):
        if quantity <= 0 or quantity > self.available:
            raise ValueError("库存不足或数量无效")
        self.available -= quantity
