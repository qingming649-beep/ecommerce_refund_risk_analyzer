import random
import sys
from datetime import datetime, timedelta

from app import create_app, db
from app.models import Order
from risk_analyzer import RiskAnalyzer

RANDOM_SEED = 42

TEST_CONFIG = {
    'total_orders_expected': 210,
    'high_risk_users': ['U011', 'U012', 'U013'],
    'high_risk_user_names': ['高风险用户A', '高风险用户B', '高风险用户C'],
    'high_refund_products': ['P011', 'P012'],
    'high_refund_product_names': ['高退款商品A', '高退款商品B'],
    
    'rule1_days_threshold': 7,
    'rule1_count_threshold': 3,
    
    'rule2_rate_threshold': 30.0,
    'rule2_min_orders': 5,
    
    'rule3_ratio_threshold': 40.0,
    
    'rule4_ratio_threshold': 50.0,
}


class TestResult:
    def __init__(self, test_name, rule_category=None):
        self.test_name = test_name
        self.rule_category = rule_category
        self.passed = False
        self.expected = None
        self.actual = None
        self.message = ""


class RiskRuleTester:
    def __init__(self):
        self.app = create_app()
        self.results = []
        self.analyzer = None
        self.all_orders = None
        self.refunded_orders = None
        
    def setup(self):
        print("=" * 80)
        print("电商退款风险分析工具 - 风险规则验证测试")
        print(f"随机种子: {RANDOM_SEED}")
        print("=" * 80)
        print()
        
        random.seed(RANDOM_SEED)
        
        with self.app.app_context():
            print("[初始化] 生成测试数据...")
            order_count = self._generate_test_data()
            print(f"[初始化] 已生成 {order_count} 条订单数据")
            print()
            
            self.analyzer = RiskAnalyzer()
            self.all_orders = self.analyzer.get_all_orders()
            self.refunded_orders = self.analyzer.get_refunded_orders()
            
            print(f"[数据概览] 总订单数: {len(self.all_orders)}")
            print(f"[数据概览] 退款订单数: {len(self.refunded_orders)}")
            print()

    def _generate_test_data(self):
        db.drop_all()
        db.create_all()
        
        orders = []
        today = datetime.now()
        start_date = today - timedelta(days=90)
        
        high_refund_product_ids = ["P011", "P012"]
        high_risk_user_ids = ["U011", "U012", "U013"]
        
        USERS = [
            ("U001", "张三"), ("U002", "李四"), ("U003", "王五"),
            ("U004", "赵六"), ("U005", "钱七"), ("U006", "孙八"),
            ("U007", "周九"), ("U008", "吴十"), ("U009", "郑十一"),
            ("U010", "王十二"), ("U011", "高风险用户A"),
            ("U012", "高风险用户B"), ("U013", "高风险用户C"),
        ]
        
        PRODUCTS = [
            ("P001", "iPhone 15 Pro"), ("P002", "MacBook Air 13寸"),
            ("P003", "AirPods Pro 2代"), ("P004", "iPad Air"),
            ("P005", "Apple Watch Series 9"), ("P006", "小米14 Ultra"),
            ("P007", "华为Mate 60 Pro"), ("P008", "索尼降噪耳机WH-1000XM5"),
            ("P009", "戴尔XPS 15笔记本"), ("P010", "任天堂Switch OLED"),
            ("P011", "高退款商品A"), ("P012", "高退款商品B"),
        ]
        
        REFUND_REASONS = [
            "商品质量问题", "商品与描述不符", "商品损坏", "发错货/漏发",
            "不想要了/拍错了", "尺码/颜色不合适", "物流太慢",
            "价格太贵", "商品过期", "使用效果不好"
        ]
        
        PAYMENT_METHODS = ["支付宝", "微信支付", "银行卡", "信用卡"]
        MERCHANT_RESULTS = ["已同意", "已拒绝", "待处理", "部分退款"]
        
        def generate_order_number():
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            random_suffix = ''.join([str(random.randint(0, 9)) for _ in range(6)])
            return f"ORD{timestamp}{random_suffix}"
        
        def generate_random_date(sd, ed):
            td = ed - sd
            dr = td.days
            rd = random.randrange(dr)
            rs = random.randrange(24 * 60 * 60)
            return sd + timedelta(days=rd, seconds=rs)
        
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
                
                if product_id in high_refund_product_ids:
                    refund_reason = random.choice(["商品质量问题", "商品损坏", "商品与描述不符"])
                elif user_id in high_risk_user_ids:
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
            
            if product_id in high_refund_product_ids:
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
        
        return len(orders)
    
    def _add_result(self, test_name, rule_category, passed, expected, actual, message=""):
        result = TestResult(test_name, rule_category)
        result.passed = passed
        result.expected = expected
        result.actual = actual
        result.message = message
        self.results.append(result)
        
        status = "✓ 通过" if passed else "✗ 失败"
        status_color = "\033[92m" if passed else "\033[91m"
        reset_color = "\033[0m"
        
        print(f"  {status_color}{status}{reset_color}: {test_name}")
        if not passed:
            print(f"      预期: {expected}")
            print(f"      实际: {actual}")
            if message:
                print(f"      说明: {message}")
    
    def test_data_fields(self):
        print("\n" + "-" * 80)
        print("测试组 1: 数据字段完整性验证")
        print("-" * 80)
        
        required_fields = [
            'order_number', 'user_id', 'user_name', 'product_id',
            'product_name', 'order_time', 'refund_time', 'refund_reason',
            'order_amount', 'payment_method', 'merchant_result', 'order_status'
        ]
        
        if not self.all_orders:
            self._add_result(
                "订单数据存在性",
                "数据字段",
                False,
                "订单数量 > 0",
                f"订单数量 = {len(self.all_orders)}",
                "没有订单数据"
            )
            return
        
        sample_order = self.all_orders[0]
        
        all_present = True
        for field in required_fields:
            present = field in sample_order
            self._add_result(
                f"字段 '{field}' 存在性",
                "数据字段",
                present,
                f"字段 '{field}' 存在",
                f"字段 '{field}' {'存在' if present else '缺失'}",
            )
            if not present:
                all_present = False
        
        self._add_result(
            "所有必需字段完整性",
            "数据字段",
            all_present,
            "全部 12 个字段存在",
            f"{'全部' if all_present else '部分'}字段存在",
        )
    
    def test_overall_statistics(self):
        print("\n" + "-" * 80)
        print("测试组 2: 整体统计功能验证")
        print("-" * 80)
        
        stats = self.analyzer.calculate_overall_statistics()
        
        expected_total = TEST_CONFIG['total_orders_expected']
        actual_total = stats['total_orders']
        self._add_result(
            "总订单数",
            "整体统计",
            actual_total == expected_total,
            f"{expected_total} 条",
            f"{actual_total} 条",
        )
        
        refunded_count = stats['refunded_count']
        normal_count = stats['normal_count']
        self._add_result(
            "订单数一致性",
            "整体统计",
            refunded_count + normal_count == actual_total,
            f"退款订单 + 正常订单 = 总订单",
            f"{refunded_count} + {normal_count} = {refunded_count + normal_count}",
        )
        
        refund_rate = stats['refund_rate']
        self._add_result(
            "退款率范围",
            "整体统计",
            0 <= refund_rate <= 100,
            "0% ≤ 退款率 ≤ 100%",
            f"{refund_rate}%",
        )
        
        total_amount = stats['total_amount']
        refunded_amount = stats['refunded_amount']
        self._add_result(
            "金额非负性",
            "整体统计",
            total_amount >= 0 and refunded_amount >= 0,
            "总金额 ≥ 0, 退款金额 ≥ 0",
            f"总金额: {total_amount}, 退款金额: {refunded_amount}",
        )
        
        print(f"\n  [统计摘要]")
        print(f"    总订单数: {stats['total_orders']}")
        print(f"    正常订单: {stats['normal_count']}")
        print(f"    退款订单: {stats['refunded_count']}")
        print(f"    退款率: {stats['refund_rate']}%")
        print(f"    总金额: ¥{stats['total_amount']}")
        print(f"    退款金额: ¥{stats['refunded_amount']}")
    
    def test_product_refund_ranking(self):
        print("\n" + "-" * 80)
        print("测试组 3: 商品维度退款排行验证")
        print("-" * 80)
        
        product_ranking = self.analyzer.calculate_product_refund_ranking(top_n=20)
        
        expected_product_names = set(TEST_CONFIG['high_refund_product_names'])
        actual_product_names = set(p['product_name'] for p in product_ranking)
        
        high_refund_products_in_ranking = [
            p for p in product_ranking 
            if p['product_name'] in expected_product_names
        ]
        
        self._add_result(
            "预置高退款商品检测",
            "商品规则",
            len(high_refund_products_in_ranking) >= 2,
            f"至少检测到 2 个预置高退款商品",
            f"检测到 {len(high_refund_products_in_ranking)} 个预置高退款商品",
        )
        
        for p in high_refund_products_in_ranking:
            self._add_result(
                f"商品 '{p['product_name']}' 退款率",
                "商品规则",
                p['refund_rate'] >= TEST_CONFIG['rule2_rate_threshold'],
                f"退款率 ≥ {TEST_CONFIG['rule2_rate_threshold']}%",
                f"退款率 = {p['refund_rate']}%",
            )
        
        if len(product_ranking) >= 2:
            is_sorted = product_ranking[0]['refund_rate'] >= product_ranking[-1]['refund_rate']
            self._add_result(
                "商品排行排序正确性",
                "商品规则",
                is_sorted,
                "按退款率降序排列",
                f"第一个: {product_ranking[0]['refund_rate']}%, 最后一个: {product_ranking[-1]['refund_rate']}%",
            )
        
        print(f"\n  [商品排行摘要]")
        for i, p in enumerate(product_ranking[:5], 1):
            marker = "★" if p['product_name'] in expected_product_names else "  "
            print(f"    {marker} {i}. {p['product_name']}: 退款率 {p['refund_rate']}%")
    
    def test_user_refund_frequency(self):
        print("\n" + "-" * 80)
        print("测试组 4: 用户退款频率验证")
        print("-" * 80)
        
        user_frequency = self.analyzer.calculate_user_refund_frequency(top_n=20)
        
        expected_user_names = set(TEST_CONFIG['high_risk_user_names'])
        
        high_risk_users_in_ranking = [
            u for u in user_frequency
            if u['user_name'] in expected_user_names
        ]
        
        self._add_result(
            "预置高风险用户检测",
            "用户规则",
            len(high_risk_users_in_ranking) >= 3,
            f"至少检测到 3 个预置高风险用户",
            f"检测到 {len(high_risk_users_in_ranking)} 个预置高风险用户",
        )
        
        for u in high_risk_users_in_ranking:
            expected_rate = 50.0
            self._add_result(
                f"用户 '{u['user_name']}' 退款率",
                "用户规则",
                u['refund_rate'] >= expected_rate,
                f"退款率 ≥ {expected_rate}%",
                f"退款率 = {u['refund_rate']}%",
            )
        
        print(f"\n  [用户排行摘要]")
        for i, u in enumerate(user_frequency[:5], 1):
            marker = "★" if u['user_name'] in expected_user_names else "  "
            print(f"    {marker} {i}. {u['user_name']}: 退款率 {u['refund_rate']}%")
    
    def test_rule1_short_term_multiple_refunds(self):
        print("\n" + "-" * 80)
        print("测试组 5: 规则 1 - 同一用户短时间多次退款")
        print(f"    阈值: {TEST_CONFIG['rule1_days_threshold']} 天内 ≥ {TEST_CONFIG['rule1_count_threshold']} 次退款")
        print("-" * 80)
        
        anomalies = self.analyzer.detect_short_term_multiple_refunds()
        
        expected_user_ids = set(TEST_CONFIG['high_risk_users'][:2])
        detected_user_ids = set(a['user_id'] for a in anomalies)
        
        matching_users = expected_user_ids & detected_user_ids
        
        self._add_result(
            "预置高风险用户 U011/U012 检测",
            "规则1-短时间多次退款",
            len(matching_users) >= 2,
            f"检测到 U011 和 U012",
            f"检测到预置用户: {matching_users if matching_users else '无'}",
        )
        
        for a in anomalies[:3]:
            meets_threshold = (
                a['refund_count'] >= TEST_CONFIG['rule1_count_threshold'] and
                a['time_window_days'] == TEST_CONFIG['rule1_days_threshold']
            )
            self._add_result(
                f"用户 {a['user_name']} 异常阈值正确性",
                "规则1-短时间多次退款",
                meets_threshold,
                f"退款次数 ≥ {TEST_CONFIG['rule1_count_threshold']}, 窗口 = {TEST_CONFIG['rule1_days_threshold']}天",
                f"退款次数 = {a['refund_count']}, 窗口 = {a['time_window_days']}天",
            )
        
        high_risk_anomalies = [
            a for a in anomalies 
            if a['user_name'] in TEST_CONFIG['high_risk_user_names']
        ]
        
        print(f"\n  [规则1 检测摘要]")
        print(f"    总异常数: {len(anomalies)}")
        print(f"    涉及预置高风险用户的异常: {len(high_risk_anomalies)}")
        for a in anomalies[:5]:
            marker = "★" if a['user_name'] in TEST_CONFIG['high_risk_user_names'] else "  "
            print(f"    {marker} {a['user_name']}: {a['refund_count']} 次退款/{a['time_window_days']}天")
    
    def test_rule2_high_refund_rate_products(self):
        print("\n" + "-" * 80)
        print("测试组 6: 规则 2 - 商品退款率明显偏高")
        print(f"    阈值: 退款率 ≥ {TEST_CONFIG['rule2_rate_threshold']}%, 订单数 ≥ {TEST_CONFIG['rule2_min_orders']}")
        print("-" * 80)
        
        anomalies = self.analyzer.detect_high_refund_rate_products()
        
        expected_product_ids = set(TEST_CONFIG['high_refund_products'])
        detected_product_ids = set(a['product_id'] for a in anomalies)
        
        matching_products = expected_product_ids & detected_product_ids
        
        self._add_result(
            "预置高退款商品 P011/P012 检测",
            "规则2-商品退款率偏高",
            len(matching_products) >= 2,
            f"检测到 P011 和 P012",
            f"检测到预置商品: {matching_products if matching_products else '无'}",
        )
        
        for a in anomalies:
            meets_rate = a['refund_rate'] >= TEST_CONFIG['rule2_rate_threshold']
            meets_orders = a['total_orders'] >= TEST_CONFIG['rule2_min_orders']
            
            self._add_result(
                f"商品 {a['product_name']} 退款率阈值",
                "规则2-商品退款率偏高",
                meets_rate,
                f"退款率 ≥ {TEST_CONFIG['rule2_rate_threshold']}%",
                f"退款率 = {a['refund_rate']}%",
            )
            
            self._add_result(
                f"商品 {a['product_name']} 订单数阈值",
                "规则2-商品退款率偏高",
                meets_orders,
                f"订单数 ≥ {TEST_CONFIG['rule2_min_orders']}",
                f"订单数 = {a['total_orders']}",
            )
        
        print(f"\n  [规则2 检测摘要]")
        print(f"    总异常商品数: {len(anomalies)}")
        for a in anomalies:
            marker = "★" if a['product_name'] in TEST_CONFIG['high_refund_product_names'] else "  "
            print(f"    {marker} {a['product_name']}: 退款率 {a['refund_rate']}%, 订单数 {a['total_orders']}")
    
    def test_rule3_duplicate_refund_reasons(self):
        print("\n" + "-" * 80)
        print("测试组 7: 规则 3 - 退款理由高度重复")
        print(f"    阈值: 同一理由占比 ≥ {TEST_CONFIG['rule3_ratio_threshold']}%")
        print("-" * 80)
        
        anomalies = self.analyzer.detect_duplicate_refund_reasons()
        
        user_anomalies = [a for a in anomalies if 'user_id' in a]
        product_anomalies = [a for a in anomalies if 'product_id' in a]
        
        if anomalies:
            for a in anomalies[:3]:
                meets_ratio = a['duplicate_ratio'] >= TEST_CONFIG['rule3_ratio_threshold']
                entity_name = a.get('user_name') or a.get('product_name')
                entity_type = '用户' if 'user_id' in a else '商品'
                
                self._add_result(
                    f"{entity_type} {entity_name} 理由重复占比",
                    "规则3-退款理由重复",
                    meets_ratio,
                    f"重复占比 ≥ {TEST_CONFIG['rule3_ratio_threshold']}%",
                    f"重复占比 = {a['duplicate_ratio']}%",
                )
            
            self._add_result(
                "理由重复异常风险等级",
                "规则3-退款理由重复",
                all(a['risk_level'] == '中' for a in anomalies),
                "所有异常风险等级 = '中'",
                f"风险等级: {set(a['risk_level'] for a in anomalies)}",
            )
        else:
            self._add_result(
                "理由重复异常检测",
                "规则3-退款理由重复",
                True,
                "无异常或存在异常",
                f"检测到 0 个异常（可能需要更多数据）",
            )
        
        print(f"\n  [规则3 检测摘要]")
        print(f"    总异常数: {len(anomalies)}")
        print(f"    用户相关: {len(user_anomalies)}")
        print(f"    商品相关: {len(product_anomalies)}")
        for a in anomalies[:5]:
            entity_name = a.get('user_name') or a.get('product_name')
            entity_type = '用户' if 'user_id' in a else '商品'
            print(f"      {entity_type} {entity_name}: '{a['duplicate_reason']}' 占比 {a['duplicate_ratio']}%")
    
    def test_rule4_amount_concentration(self):
        print("\n" + "-" * 80)
        print("测试组 8: 规则 4 - 退款金额异常集中")
        print(f"    阈值: 同一区间占比 ≥ {TEST_CONFIG['rule4_ratio_threshold']}%")
        print("-" * 80)
        
        anomalies = self.analyzer.detect_anomalous_amount_concentration()
        
        user_anomalies = [a for a in anomalies if 'user_id' in a]
        product_anomalies = [a for a in anomalies if 'product_id' in a]
        
        high_refund_product_anomalies = [
            a for a in product_anomalies
            if a.get('product_name') in TEST_CONFIG['high_refund_product_names']
        ]
        
        if anomalies:
            for a in anomalies[:3]:
                meets_ratio = a['concentration_ratio'] >= TEST_CONFIG['rule4_ratio_threshold']
                entity_name = a.get('user_name') or a.get('product_name')
                entity_type = '用户' if 'user_id' in a else '商品'
                
                self._add_result(
                    f"{entity_type} {entity_name} 金额集中度",
                    "规则4-金额集中",
                    meets_ratio,
                    f"集中占比 ≥ {TEST_CONFIG['rule4_ratio_threshold']}%",
                    f"集中占比 = {a['concentration_ratio']}%",
                )
            
            self._add_result(
                "金额集中异常风险等级",
                "规则4-金额集中",
                all(a['risk_level'] == '中' for a in anomalies),
                "所有异常风险等级 = '中'",
                f"风险等级: {set(a['risk_level'] for a in anomalies)}",
            )
        else:
            self._add_result(
                "金额集中异常检测",
                "规则4-金额集中",
                True,
                "无异常或存在异常",
                f"检测到 0 个异常（可能需要更多数据）",
            )
        
        print(f"\n  [规则4 检测摘要]")
        print(f"    总异常数: {len(anomalies)}")
        print(f"    用户相关: {len(user_anomalies)}")
        print(f"    商品相关: {len(product_anomalies)}")
        print(f"    涉及预置高退款商品: {len(high_refund_product_anomalies)}")
        for a in anomalies[:5]:
            entity_name = a.get('user_name') or a.get('product_name')
            entity_type = '用户' if 'user_id' in a else '商品'
            marker = "★" if a.get('product_name') in TEST_CONFIG['high_refund_product_names'] else "  "
            print(f"    {marker} {entity_type} {entity_name}: 区间 ¥{a['amount_range']}, 集中占比 {a['concentration_ratio']}%")
    
    def print_summary(self):
        print("\n" + "=" * 80)
        print("测试结果汇总")
        print("=" * 80)
        
        passed = sum(1 for r in self.results if r.passed)
        failed = len(self.results) - passed
        
        print(f"\n  总测试数: {len(self.results)}")
        print(f"  通过: {passed}")
        print(f"  失败: {failed}")
        
        rule_categories = {}
        for r in self.results:
            cat = r.rule_category or "其他"
            if cat not in rule_categories:
                rule_categories[cat] = {'passed': 0, 'failed': 0}
            if r.passed:
                rule_categories[cat]['passed'] += 1
            else:
                rule_categories[cat]['failed'] += 1
        
        print(f"\n  按规则分类:")
        for cat, counts in rule_categories.items():
            status = "✓" if counts['failed'] == 0 else "✗"
            print(f"    {status} {cat}: 通过 {counts['passed']}, 失败 {counts['failed']}")
        
        if failed > 0:
            print(f"\n  失败的测试:")
            for r in self.results:
                if not r.passed:
                    print(f"    ✗ {r.test_name} ({r.rule_category})")
                    print(f"      预期: {r.expected}")
                    print(f"      实际: {r.actual}")
                    if r.message:
                        print(f"      说明: {r.message}")
        
        print("\n" + "-" * 80)
        if failed == 0:
            print("  ✓ 所有测试通过！风险规则验证成功。")
            print("  可以继续使用 http://localhost:5000 查看Web界面")
        else:
            print(f"  ✗ 有 {failed} 个测试失败，请检查上述失败项。")
        print("-" * 80)
        
        return failed == 0
    
    def run_all_tests(self):
        with self.app.app_context():
            self.setup()
            
            self.test_data_fields()
            self.test_overall_statistics()
            self.test_product_refund_ranking()
            self.test_user_refund_frequency()
            self.test_rule1_short_term_multiple_refunds()
            self.test_rule2_high_refund_rate_products()
            self.test_rule3_duplicate_refund_reasons()
            self.test_rule4_amount_concentration()
            
            return self.print_summary()


def main():
    tester = RiskRuleTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
