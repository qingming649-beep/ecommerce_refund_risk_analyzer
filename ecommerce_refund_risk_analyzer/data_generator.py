import random
from datetime import datetime, timedelta
from app import db
from app.models import Order

REFUND_REASONS = [
    "商品质量问题",
    "商品与描述不符",
    "商品损坏",
    "发错货/漏发",
    "不想要了/拍错了",
    "尺码/颜色不合适",
    "物流太慢",
    "价格太贵",
    "商品过期",
    "使用效果不好"
]

PAYMENT_METHODS = ["支付宝", "微信支付", "银行卡", "信用卡"]
MERCHANT_RESULTS = ["已同意", "已拒绝", "待处理", "部分退款"]
ORDER_STATUSES = ["正常", "已退款"]

USERS = [
    ("U001", "张三"),
    ("U002", "李四"),
    ("U003", "王五"),
    ("U004", "赵六"),
    ("U005", "钱七"),
    ("U006", "孙八"),
    ("U007", "周九"),
    ("U008", "吴十"),
    ("U009", "郑十一"),
    ("U010", "王十二"),
    ("U011", "高风险用户A"),
    ("U012", "高风险用户B"),
    ("U013", "高风险用户C"),
]

PRODUCTS = [
    ("P001", "iPhone 15 Pro"),
    ("P002", "MacBook Air 13寸"),
    ("P003", "AirPods Pro 2代"),
    ("P004", "iPad Air"),
    ("P005", "Apple Watch Series 9"),
    ("P006", "小米14 Ultra"),
    ("P007", "华为Mate 60 Pro"),
    ("P008", "索尼降噪耳机WH-1000XM5"),
    ("P009", "戴尔XPS 15笔记本"),
    ("P010", "任天堂Switch OLED"),
    ("P011", "高退款商品A"),
    ("P012", "高退款商品B"),
]


def generate_order_number(prefix="ORD"):
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_suffix = ''.join([str(random.randint(0, 9)) for _ in range(6)])
    return f"{prefix}{timestamp}{random_suffix}"


def generate_random_date(start_date, end_date):
    time_delta = end_date - start_date
    days_range = time_delta.days
    random_days = random.randrange(days_range)
    random_seconds = random.randrange(24 * 60 * 60)
    return start_date + timedelta(days=random_days, seconds=random_seconds)


def generate_sample_data():
    db.drop_all()
    db.create_all()

    orders = []
    today = datetime.now()
    start_date = today - timedelta(days=90)

    high_refund_product_ids = ["P011", "P012"]
    high_risk_user_ids = ["U011", "U012", "U013"]
    
    high_risk_users = [u for u in USERS if u[0] in high_risk_user_ids]
    high_refund_products = [p for p in PRODUCTS if p[0] in high_refund_product_ids]

    normal_refund_rate = 0.15
    high_product_refund_rate = 0.6
    high_user_refund_rate = 0.7

    for i in range(200):
        order_number = generate_order_number()
        
        if i < 30:
            user_id, user_name = random.choice(high_risk_users)
        else:
            user_id, user_name = random.choice(USERS)
        
        if i < 25:
            product_id, product_name = random.choice(high_refund_products)
        else:
            product_id, product_name = random.choice(PRODUCTS)
        
        order_time = generate_random_date(start_date, today)
        
        if product_id in high_refund_product_ids:
            is_refunded = random.random() < high_product_refund_rate
        elif user_id in high_risk_user_ids:
            is_refunded = random.random() < high_user_refund_rate
        else:
            is_refunded = random.random() < normal_refund_rate
        
        if is_refunded:
            refund_time = order_time + timedelta(
                days=random.randint(0, 14),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59)
            )
            
            if product_id in high_refund_products:
                refund_reason = random.choice(["商品质量问题", "商品损坏", "商品与描述不符"])
            elif user_id in high_risk_users:
                refund_reason = random.choice(["不想要了/拍错了", "价格太贵", "使用效果不好"])
            else:
                refund_reason = random.choice(REFUND_REASONS)
            
            merchant_result = random.choice(MERCHANT_RESULTS)
            order_status = "已退款"
        else:
            refund_time = None
            refund_reason = None
            merchant_result = None
            order_status = "正常"
        
        if product_id in high_refund_products:
            order_amount = random.uniform(99, 199)
        else:
            order_amount = random.uniform(99, 9999)
        
        payment_method = random.choice(PAYMENT_METHODS)

        order = Order(
            order_number=order_number,
            user_id=user_id,
            user_name=user_name,
            product_id=product_id,
            product_name=product_name,
            order_time=order_time,
            refund_time=refund_time,
            refund_reason=refund_reason,
            order_amount=round(order_amount, 2),
            payment_method=payment_method,
            merchant_result=merchant_result if merchant_result else "无需处理",
            order_status=order_status
        )
        orders.append(order)
    
    for user_id in ["U011", "U012"]:
        user_name = next(u[1] for u in USERS if u[0] == user_id)
        base_date = today - timedelta(days=3)
        
        for i in range(5):
            order_number = generate_order_number()
            product_id, product_name = random.choice(PRODUCTS)
            order_time = base_date + timedelta(hours=i * 2)
            refund_time = order_time + timedelta(hours=random.randint(1, 6))
            
            order = Order(
                order_number=order_number,
                user_id=user_id,
                user_name=user_name,
                product_id=product_id,
                product_name=product_name,
                order_time=order_time,
                refund_time=refund_time,
                refund_reason="不想要了/拍错了",
                order_amount=round(random.uniform(100, 500), 2),
                payment_method=random.choice(PAYMENT_METHODS),
                merchant_result="已同意",
                order_status="已退款"
            )
            orders.append(order)

    db.session.bulk_save_objects(orders)
    db.session.commit()
    
    print(f"已生成 {len(orders)} 条订单数据")
    return len(orders)


if __name__ == "__main__":
    from app import create_app
    app = create_app()
    with app.app_context():
        generate_sample_data()
