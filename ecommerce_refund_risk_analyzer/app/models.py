from datetime import datetime
from app import db


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(50), unique=True, nullable=False)
    user_id = db.Column(db.String(100), nullable=False)
    user_name = db.Column(db.String(100), nullable=False)
    product_id = db.Column(db.String(100), nullable=False)
    product_name = db.Column(db.String(200), nullable=False)
    order_time = db.Column(db.DateTime, nullable=False)
    refund_time = db.Column(db.DateTime, nullable=True)
    refund_reason = db.Column(db.String(500), nullable=True)
    order_amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)
    merchant_result = db.Column(db.String(50), nullable=False)
    order_status = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'order_number': self.order_number,
            'user_id': self.user_id,
            'user_name': self.user_name,
            'product_id': self.product_id,
            'product_name': self.product_name,
            'order_time': self.order_time.strftime('%Y-%m-%d %H:%M:%S') if self.order_time else None,
            'refund_time': self.refund_time.strftime('%Y-%m-%d %H:%M:%S') if self.refund_time else None,
            'refund_reason': self.refund_reason,
            'order_amount': self.order_amount,
            'payment_method': self.payment_method,
            'merchant_result': self.merchant_result,
            'order_status': self.order_status
        }
