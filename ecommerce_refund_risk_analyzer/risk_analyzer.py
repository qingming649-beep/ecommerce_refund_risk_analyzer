from datetime import datetime, timedelta
from collections import Counter
import pandas as pd
import numpy as np
from app.models import Order
from app import db


class RiskAnalyzer:
    def __init__(self, config=None):
        self.config = config or {
            'user_short_term_refund_days': 7,
            'user_short_term_refund_threshold': 3,
            'product_high_refund_rate_threshold': 0.3,
            'refund_reason_duplicate_threshold': 0.4,
            'amount_concentration_threshold': 0.5,
        }

    def get_all_orders(self):
        orders = Order.query.all()
        return [o.to_dict() for o in orders]

    def get_refunded_orders(self):
        orders = Order.query.filter_by(order_status='已退款').all()
        return [o.to_dict() for o in orders]

    def get_normal_orders(self):
        orders = Order.query.filter_by(order_status='正常').all()
        return [o.to_dict() for o in orders]

    def calculate_overall_statistics(self):
        all_orders = self.get_all_orders()
        refunded_orders = self.get_refunded_orders()
        
        total_orders = len(all_orders)
        refunded_count = len(refunded_orders)
        normal_count = total_orders - refunded_count
        
        refund_rate = (refunded_count / total_orders * 100) if total_orders > 0 else 0
        
        total_amount = sum(o['order_amount'] for o in all_orders)
        refunded_amount = sum(o['order_amount'] for o in refunded_orders)
        refund_amount_rate = (refunded_amount / total_amount * 100) if total_amount > 0 else 0
        
        avg_order_amount = total_amount / total_orders if total_orders > 0 else 0
        avg_refund_amount = refunded_amount / refunded_count if refunded_count > 0 else 0
        
        return {
            'total_orders': total_orders,
            'refunded_count': refunded_count,
            'normal_count': normal_count,
            'refund_rate': round(refund_rate, 2),
            'total_amount': round(total_amount, 2),
            'refunded_amount': round(refunded_amount, 2),
            'refund_amount_rate': round(refund_amount_rate, 2),
            'avg_order_amount': round(avg_order_amount, 2),
            'avg_refund_amount': round(avg_refund_amount, 2)
        }

    def calculate_product_refund_ranking(self, top_n=10):
        all_orders = self.get_all_orders()
        df = pd.DataFrame(all_orders)
        
        if df.empty:
            return []
        
        product_stats = df.groupby(['product_id', 'product_name']).agg({
            'order_number': 'count',
            'order_status': lambda x: (x == '已退款').sum(),
            'order_amount': 'sum'
        }).reset_index()
        
        product_stats.columns = [
            'product_id', 'product_name', 'total_orders', 
            'refunded_orders', 'total_sales'
        ]
        
        product_stats['refund_rate'] = (
            product_stats['refunded_orders'] / product_stats['total_orders'] * 100
        ).round(2)
        
        product_stats['refund_amount_rate'] = (
            product_stats.apply(lambda x: 
                (x['total_sales'] * x['refund_rate'] / 100) / x['total_sales'] * 100 
                if x['total_sales'] > 0 else 0, axis=1)
        ).round(2)
        
        product_stats = product_stats.sort_values(
            by='refund_rate', ascending=False
        ).head(top_n)
        
        return product_stats.to_dict('records')

    def calculate_user_refund_frequency(self, top_n=10):
        all_orders = self.get_all_orders()
        df = pd.DataFrame(all_orders)
        
        if df.empty:
            return []
        
        user_stats = df.groupby(['user_id', 'user_name']).agg({
            'order_number': 'count',
            'order_status': lambda x: (x == '已退款').sum(),
            'order_amount': 'sum'
        }).reset_index()
        
        user_stats.columns = [
            'user_id', 'user_name', 'total_orders', 
            'refunded_orders', 'total_spent'
        ]
        
        user_stats['refund_rate'] = (
            user_stats['refunded_orders'] / user_stats['total_orders'] * 100
        ).round(2)
        
        user_stats = user_stats.sort_values(
            by='refund_rate', ascending=False
        ).head(top_n)
        
        return user_stats.to_dict('records')

    def detect_short_term_multiple_refunds(self):
        refunded_orders = self.get_refunded_orders()
        if not refunded_orders:
            return []
        
        days_threshold = self.config['user_short_term_refund_days']
        count_threshold = self.config['user_short_term_refund_threshold']
        
        df = pd.DataFrame(refunded_orders)
        df['refund_time'] = pd.to_datetime(df['refund_time'])
        
        anomalies = []
        
        user_groups = df.groupby('user_id')
        for user_id, group in user_groups:
            user_name = group['user_name'].iloc[0]
            group = group.sort_values('refund_time')
            
            for idx, row in group.iterrows():
                window_end = row['refund_time'] + timedelta(days=days_threshold)
                window_orders = group[
                    (group['refund_time'] >= row['refund_time']) & 
                    (group['refund_time'] <= window_end)
                ]
                
                if len(window_orders) >= count_threshold:
                    anomalies.append({
                        'user_id': user_id,
                        'user_name': user_name,
                        'refund_count': len(window_orders),
                        'time_window_days': days_threshold,
                        'start_time': row['refund_time'].strftime('%Y-%m-%d %H:%M:%S'),
                        'end_time': window_orders.iloc[-1]['refund_time'].strftime('%Y-%m-%d %H:%M:%S'),
                        'orders': window_orders[['order_number', 'product_name', 'order_amount', 'refund_reason']].to_dict('records'),
                        'risk_level': '高',
                        'description': f'用户 {user_name} 在 {days_threshold} 天内退款 {len(window_orders)} 次，超过阈值 {count_threshold} 次'
                    })
        
        seen = set()
        unique_anomalies = []
        for a in anomalies:
            key = f"{a['user_id']}_{a['start_time']}"
            if key not in seen:
                seen.add(key)
                unique_anomalies.append(a)
        
        return sorted(unique_anomalies, key=lambda x: x['refund_count'], reverse=True)

    def detect_high_refund_rate_products(self):
        all_orders = self.get_all_orders()
        if not all_orders:
            return []
        
        threshold = self.config['product_high_refund_rate_threshold'] * 100
        
        df = pd.DataFrame(all_orders)
        
        product_stats = df.groupby(['product_id', 'product_name']).agg({
            'order_number': 'count',
            'order_status': lambda x: (x == '已退款').sum()
        }).reset_index()
        
        product_stats.columns = ['product_id', 'product_name', 'total_orders', 'refunded_orders']
        product_stats['refund_rate'] = (
            product_stats['refunded_orders'] / product_stats['total_orders'] * 100
        ).round(2)
        
        high_risk_products = product_stats[
            (product_stats['refund_rate'] >= threshold) & 
            (product_stats['total_orders'] >= 5)
        ]
        
        anomalies = []
        for _, row in high_risk_products.iterrows():
            anomalies.append({
                'product_id': row['product_id'],
                'product_name': row['product_name'],
                'total_orders': int(row['total_orders']),
                'refunded_orders': int(row['refunded_orders']),
                'refund_rate': row['refund_rate'],
                'threshold': threshold,
                'risk_level': '高',
                'description': f"商品 {row['product_name']} 退款率 {row['refund_rate']}%，超过阈值 {threshold}%"
            })
        
        return sorted(anomalies, key=lambda x: x['refund_rate'], reverse=True)

    def detect_duplicate_refund_reasons(self):
        refunded_orders = self.get_refunded_orders()
        if not refunded_orders:
            return []
        
        threshold = self.config['refund_reason_duplicate_threshold']
        
        df = pd.DataFrame(refunded_orders)
        
        anomalies = []
        
        user_groups = df.groupby('user_id')
        for user_id, group in user_groups:
            if len(group) < 3:
                continue
            
            user_name = group['user_name'].iloc[0]
            reason_counts = Counter(group['refund_reason'].dropna())
            
            if not reason_counts:
                continue
            
            total_reasons = len(group)
            most_common_reason, count = reason_counts.most_common(1)[0]
            ratio = count / total_reasons
            
            if ratio >= threshold and count >= 2:
                anomalies.append({
                    'user_id': user_id,
                    'user_name': user_name,
                    'total_refunds': total_reasons,
                    'duplicate_reason': most_common_reason,
                    'duplicate_count': count,
                    'duplicate_ratio': round(ratio * 100, 2),
                    'threshold': round(threshold * 100, 2),
                    'risk_level': '中',
                    'description': f"用户 {user_name} 的退款理由高度重复，'{most_common_reason}' 占比 {round(ratio * 100, 2)}%"
                })
        
        product_groups = df.groupby('product_id')
        for product_id, group in product_groups:
            if len(group) < 5:
                continue
            
            product_name = group['product_name'].iloc[0]
            reason_counts = Counter(group['refund_reason'].dropna())
            
            if not reason_counts:
                continue
            
            total_reasons = len(group)
            most_common_reason, count = reason_counts.most_common(1)[0]
            ratio = count / total_reasons
            
            if ratio >= threshold and count >= 3:
                anomalies.append({
                    'product_id': product_id,
                    'product_name': product_name,
                    'total_refunds': total_reasons,
                    'duplicate_reason': most_common_reason,
                    'duplicate_count': count,
                    'duplicate_ratio': round(ratio * 100, 2),
                    'threshold': round(threshold * 100, 2),
                    'risk_level': '中',
                    'description': f"商品 {product_name} 的退款理由高度重复，'{most_common_reason}' 占比 {round(ratio * 100, 2)}%"
                })
        
        return sorted(anomalies, key=lambda x: x['duplicate_ratio'], reverse=True)

    def detect_anomalous_amount_concentration(self):
        refunded_orders = self.get_refunded_orders()
        if not refunded_orders:
            return []
        
        threshold = self.config['amount_concentration_threshold']
        
        df = pd.DataFrame(refunded_orders)
        
        anomalies = []
        
        user_groups = df.groupby('user_id')
        for user_id, group in user_groups:
            if len(group) < 5:
                continue
            
            user_name = group['user_name'].iloc[0]
            amounts = group['order_amount'].values
            
            bins = np.linspace(
                amounts.min(), 
                amounts.max(), 
                max(3, int(len(amounts) / 2))
            )
            if len(bins) > 1:
                digitized = np.digitize(amounts, bins)
                bin_counts = Counter(digitized)
                
                if bin_counts:
                    most_common_bin, count = bin_counts.most_common(1)[0]
                    ratio = count / len(amounts)
                    
                    if ratio >= threshold:
                        bin_start = bins[most_common_bin - 1] if most_common_bin - 1 < len(bins) else bins[-1]
                        bin_end = bins[most_common_bin] if most_common_bin < len(bins) else bins[-1]
                        
                        anomalies.append({
                            'user_id': user_id,
                            'user_name': user_name,
                            'total_refunds': len(amounts),
                            'concentrated_count': count,
                            'concentration_ratio': round(ratio * 100, 2),
                            'amount_range': f"{round(bin_start, 2)} - {round(bin_end, 2)}",
                            'threshold': round(threshold * 100, 2),
                            'risk_level': '中',
                            'description': f"用户 {user_name} 的退款金额异常集中，{count} 笔退款集中在 {round(bin_start, 2)} - {round(bin_end, 2)} 区间，占比 {round(ratio * 100, 2)}%"
                        })
        
        product_groups = df.groupby('product_id')
        for product_id, group in product_groups:
            if len(group) < 10:
                continue
            
            product_name = group['product_name'].iloc[0]
            amounts = group['order_amount'].values
            
            if len(np.unique(amounts)) < 3:
                continue
            
            bins = np.linspace(amounts.min(), amounts.max(), 5)
            digitized = np.digitize(amounts, bins)
            bin_counts = Counter(digitized)
            
            if bin_counts:
                most_common_bin, count = bin_counts.most_common(1)[0]
                ratio = count / len(amounts)
                
                if ratio >= threshold:
                    bin_start = bins[most_common_bin - 1] if most_common_bin - 1 < len(bins) else bins[-1]
                    bin_end = bins[most_common_bin] if most_common_bin < len(bins) else bins[-1]
                    
                    anomalies.append({
                        'product_id': product_id,
                        'product_name': product_name,
                        'total_refunds': len(amounts),
                        'concentrated_count': count,
                        'concentration_ratio': round(ratio * 100, 2),
                        'amount_range': f"{round(bin_start, 2)} - {round(bin_end, 2)}",
                        'threshold': round(threshold * 100, 2),
                        'risk_level': '中',
                        'description': f"商品 {product_name} 的退款金额异常集中，{count} 笔退款集中在 {round(bin_start, 2)} - {round(bin_end, 2)} 区间，占比 {round(ratio * 100, 2)}%"
                    })
        
        return sorted(anomalies, key=lambda x: x['concentration_ratio'], reverse=True)

    def get_all_anomalies(self):
        return {
            'short_term_multiple_refunds': self.detect_short_term_multiple_refunds(),
            'high_refund_rate_products': self.detect_high_refund_rate_products(),
            'duplicate_refund_reasons': self.detect_duplicate_refund_reasons(),
            'anomalous_amount_concentration': self.detect_anomalous_amount_concentration()
        }

    def get_risk_summary(self):
        anomalies = self.get_all_anomalies()
        stats = self.calculate_overall_statistics()
        
        high_risk_count = 0
        medium_risk_count = 0
        
        for anomaly_type, items in anomalies.items():
            for item in items:
                if item.get('risk_level') == '高':
                    high_risk_count += 1
                elif item.get('risk_level') == '中':
                    medium_risk_count += 1
        
        return {
            'overall_statistics': stats,
            'anomaly_types': {
                'short_term_multiple_refunds': {
                    'count': len(anomalies['short_term_multiple_refunds']),
                    'description': '用户短时间多次退款'
                },
                'high_refund_rate_products': {
                    'count': len(anomalies['high_refund_rate_products']),
                    'description': '商品退款率异常偏高'
                },
                'duplicate_refund_reasons': {
                    'count': len(anomalies['duplicate_refund_reasons']),
                    'description': '退款理由高度重复'
                },
                'anomalous_amount_concentration': {
                    'count': len(anomalies['anomalous_amount_concentration']),
                    'description': '退款金额异常集中'
                }
            },
            'risk_summary': {
                'high_risk_count': high_risk_count,
                'medium_risk_count': medium_risk_count,
                'total_anomalies': high_risk_count + medium_risk_count
            }
        }
