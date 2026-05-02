from flask import Blueprint, render_template, jsonify, request
from app.models import Order
from risk_analyzer import RiskAnalyzer
from app import db

main = Blueprint('main', __name__)


@main.route('/')
def index():
    analyzer = RiskAnalyzer()
    risk_summary = analyzer.get_risk_summary()
    return render_template('index.html', risk_summary=risk_summary)


@main.route('/orders')
def orders():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status', 'all', type=str)
    
    query = Order.query
    
    if status == 'refunded':
        query = query.filter_by(order_status='已退款')
    elif status == 'normal':
        query = query.filter_by(order_status='正常')
    
    pagination = query.order_by(Order.order_time.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    orders = [o.to_dict() for o in pagination.items]
    
    return render_template(
        'orders.html',
        orders=orders,
        pagination=pagination,
        current_status=status
    )


@main.route('/statistics')
def statistics():
    analyzer = RiskAnalyzer()
    
    stats = analyzer.calculate_overall_statistics()
    product_ranking = analyzer.calculate_product_refund_ranking(top_n=15)
    user_frequency = analyzer.calculate_user_refund_frequency(top_n=15)
    
    return render_template(
        'statistics.html',
        stats=stats,
        product_ranking=product_ranking,
        user_frequency=user_frequency
    )


@main.route('/anomalies')
def anomalies():
    analyzer = RiskAnalyzer()
    all_anomalies = analyzer.get_all_anomalies()
    
    return render_template(
        'anomalies.html',
        anomalies=all_anomalies
    )


@main.route('/api/stats')
def api_stats():
    analyzer = RiskAnalyzer()
    stats = analyzer.calculate_overall_statistics()
    return jsonify(stats)


@main.route('/api/products')
def api_products():
    analyzer = RiskAnalyzer()
    products = analyzer.calculate_product_refund_ranking()
    return jsonify(products)


@main.route('/api/users')
def api_users():
    analyzer = RiskAnalyzer()
    users = analyzer.calculate_user_refund_frequency()
    return jsonify(users)


@main.route('/api/anomalies')
def api_anomalies():
    analyzer = RiskAnalyzer()
    anomalies = analyzer.get_all_anomalies()
    return jsonify(anomalies)


@main.route('/api/orders')
def api_orders():
    analyzer = RiskAnalyzer()
    orders = analyzer.get_all_orders()
    return jsonify(orders)
