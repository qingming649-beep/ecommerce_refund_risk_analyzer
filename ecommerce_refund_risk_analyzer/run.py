from app import create_app, db
from data_generator import generate_sample_data

app = create_app()


@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'app': app}


def init_database():
    with app.app_context():
        db.create_all()
        print("数据库初始化完成")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == 'init':
            init_database()
        elif sys.argv[1] == 'generate':
            with app.app_context():
                count = generate_sample_data()
                print(f"已生成 {count} 条订单数据")
        elif sys.argv[1] == 'run':
            app.run(debug=True, host='0.0.0.0', port=5000)
    else:
        print("正在初始化数据库并生成示例数据...")
        with app.app_context():
            count = generate_sample_data()
            print(f"已生成 {count} 条订单数据")
        print("\n启动Web服务器...")
        print("访问 http://localhost:5000 查看退款风险分析工具")
        print("按 Ctrl+C 停止服务器\n")
        app.run(debug=True, host='0.0.0.0', port=5000)
