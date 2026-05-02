import os

basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'refund-risk-analyzer-secret-key-2024'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'ecommerce_risk.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    RISK_CONFIG = {
        'user_short_term_refund_days': 7,
        'user_short_term_refund_threshold': 3,
        'product_high_refund_rate_threshold': 0.3,
        'refund_reason_duplicate_threshold': 0.4,
        'amount_concentration_threshold': 0.5,
    }
