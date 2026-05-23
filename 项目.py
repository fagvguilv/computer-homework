"""
物流快递包裹追踪管理系统
功能包括：包裹揽收、状态更新、查询、统计、加急件管理等
"""

import os
import sys
from datetime import datetime
from typing import List, Optional


class PackageStatus:
    """包裹状态枚举"""
    RECEIVED = 0  # 已揽件
    TRANSIT = 1  # 运输中
    DELIVERING = 2  # 派送中
    SIGNED = 3  # 已签收
    ABNORMAL = 4  # 异常/滞留

    STATUS_MAP = {
        0: "已揽件",
        1: "运输中",
        2: "派送中",
        3: "已签收",
        4: "异常/滞留"
    }

    @classmethod
    def get_text(cls, status: int) -> str:
        """获取状态文本"""
        return cls.STATUS_MAP.get(status, "未知状态")


class Package:
    """包裹类"""

    def __init__(self, tracking_id: str, receiver_name: str, phone: str,
                 weight: float, is_urgent: bool = False):
        """
        初始化包裹
        :param tracking_id: 快递单号
        :param receiver_name: 收件人姓名
        :param phone: 联系电话
        :param weight: 包裹重量(kg)
        :param is_urgent: 是否加急件
        """
        self.tracking_id = tracking_id
        self.receiver_name = receiver_name
        self.phone = phone
        self.weight = weight
        self.status = PackageStatus.RECEIVED
        self.is_urgent = is_urgent
        self.shipping_fee = self.calculate_shipping_fee()
        self.pickup_code = self.generate_pickup_code()
        self.create_time = datetime.now()
        self.status_history = [(PackageStatus.RECEIVED, datetime.now())]  # 状态历史记录

    def calculate_shipping_fee(self) -> float:
        """
        计算运费
        规则：首重1kg内10元，超出部分每kg 5元
        加急件运费翻倍
        """
        base_fee = 10.0  # 首重费用
        extra_per_kg = 5.0  # 超重每kg费用

        if self.weight <= 1.0:
            fee = base_fee
        else:
            fee = base_fee + (self.weight - 1.0) * extra_per_kg

        # 加急件运费翻倍
        if self.is_urgent:
            fee *= 2

        return round(fee, 2)

    def generate_pickup_code(self) -> str:
        """
        生成取件码
        基于单号后四位 + 两位校验码
        """
        if len(self.tracking_id) >= 4:
            # 取单号后四位
            last_four = self.tracking_id[-4:]

            # 计算校验码（后四位数字和取模100）
            digit_sum = sum(int(c) for c in last_four if c.isdigit())
            check_code = digit_sum % 100

            return f"{last_four}{check_code:02d}"
        else:
            return "000000"

    def update_status(self, new_status: int) -> bool:
        """
        更新包裹状态
        状态只能向后流转，不能逆转
        """
        if new_status <= self.status:
            return False

        self.status = new_status
        self.status_history.append((new_status, datetime.now()))
        return True

    def get_status_text(self) -> str:
        """获取当前状态文本"""
        return PackageStatus.get_text(self.status)

    def get_trajectory(self) -> str:
        """获取物流轨迹"""
        trajectory = []
        status_order = [0, 1, 2, 3]

        for status in status_order:
            if status <= self.status and status != PackageStatus.ABNORMAL:
                trajectory.append(PackageStatus.get_text(status))

        if self.status == PackageStatus.ABNORMAL:
            trajectory.append(PackageStatus.get_text(PackageStatus.ABNORMAL))

        return " -> ".join(trajectory)

    def __str__(self) -> str:
        """字符串表示"""
        return (f"单号: {self.tracking_id} | 收件人: {self.receiver_name} | "
                f"状态: {self.get_status_text()} | 运费: ¥{self.shipping_fee}")


class PackageManager:
    """包裹管理器"""

    def __init__(self):
        self.packages: List[Package] = []

    def add_package(self, tracking_id: str, receiver_name: str,
                    phone: str, weight: float, is_urgent: bool = False) -> bool:
        """
        添加新包裹
        :return: 是否添加成功
        """
        # 检查单号是否已存在
        if self.find_package(tracking_id):
            print(f"错误：快递单号 {tracking_id} 已存在！")
            return False

        # 检查系统容量（可选，这里设置上限1000）
        if len(self.packages) >= 1000:
            print("错误：系统已满，无法添加新包裹！")
            return False

        try:
            package = Package(tracking_id, receiver_name, phone, weight, is_urgent)
            self.packages.append(package)
            print(f"\n包裹揽收成功！")
            print(f"快递单号: {package.tracking_id}")
            print(f"运费: ¥{package.shipping_fee}")
            print(f"取件码: {package.pickup_code}")
            print(f"当前状态: {package.get_status_text()}")
            return True
        except Exception as e:
            print(f"添加包裹失败：{e}")
            return False

    def find_package(self, tracking_id: str) -> Optional[Package]:
        """根据单号查找包裹"""
        for package in self.packages:
            if package.tracking_id == tracking_id:
                return package
        return None

    def find_packages_by_phone(self, phone_suffix: str) -> List[Package]:
        """根据手机号后四位查找包裹"""
        result = []
        for package in self.packages:
            if len(package.phone) >= 4 and package.phone[-4:] == phone_suffix:
                result.append(package)
        return result

    def update_package_status(self, tracking_id: str, new_status: int) -> bool:
        """
        更新包裹状态
        :return: 是否更新成功
        """
        package = self.find_package(tracking_id)
        if not package:
            print(f"未找到快递单号：{tracking_id}")
            return False

        if not package.update_status(new_status):
            print(f"状态更新失败：不能从'{package.get_status_text()}'"
                  f"改为'{PackageStatus.get_text(new_status)}'")
            return False

        print(f"状态更新成功！当前状态：{package.get_status_text()}")
        return True

    def delete_signed_packages(self) -> int:
        """删除所有已签收的包裹"""
        original_count = len(self.packages)
        self.packages = [p for p in self.packages
                         if p.status != PackageStatus.SIGNED]
        deleted_count = original_count - len(self.packages)
        return deleted_count

    def get_packages_sorted_by_fee(self) -> List[Package]:
        """获取按运费降序排列的包裹列表"""
        return sorted(self.packages, key=lambda p: p.shipping_fee, reverse=True)

    def get_statistics(self) -> dict:
        """获取统计信息"""
        stats = {
            'total': len(self.packages),
            'abnormal': 0,
            'total_fee': 0.0,
            'status_count': {
                PackageStatus.RECEIVED: 0,
                PackageStatus.TRANSIT: 0,
                PackageStatus.DELIVERING: 0,
                PackageStatus.SIGNED: 0,
                PackageStatus.ABNORMAL: 0
            }
        }

        for package in self.packages:
            # 统计异常包裹
            if package.status == PackageStatus.ABNORMAL:
                stats['abnormal'] += 1

            # 统计运费
            stats['total_fee'] += package.shipping_fee

            # 统计各状态数量
            stats['status_count'][package.status] += 1

        stats['total_fee'] = round(stats['total_fee'], 2)
        return stats

    def get_urgent_packages(self) -> List[Package]:
        """获取所有加急件"""
        return [p for p in self.packages if p.is_urgent]

    def mark_as_urgent(self, tracking_id: str) -> bool:
        """标记包裹为加急件"""
        package = self.find_package(tracking_id)
        if not package:
            print(f"未找到快递单号：{tracking_id}")
            return False

        if package.is_urgent:
            print("该包裹已经是加急件！")
            return False

        package.is_urgent = True
        # 重新计算运费
        old_fee = package.shipping_fee
        package.shipping_fee = package.calculate_shipping_fee()
        print(f"标记成功！运费从 ¥{old_fee} 更新为 ¥{package.shipping_fee}")
        return True


class PackageSystem:
    """包裹追踪管理系统"""

    def __init__(self):
        self.manager = PackageManager()

    def clear_screen(self):
        """清屏"""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self):
        """打印系统标题"""
        print("=" * 50)
        print("        物流快递包裹追踪管理系统")
        print("=" * 50)

    def print_menu(self):
        """打印菜单"""
        print("\n" + "=" * 50)
        print("           功 能 菜 单")
        print("=" * 50)
        print("1. 包裹揽收（添加入库）")
        print("2. 物流状态更新")
        print("3. 单号精确查询")
        print("4. 手机号查询")
        print("5. 清理已签收包裹")
        print("6. 列表显示所有包裹（按运费排序）")
        print("7. 数据统计")
        print("8. 加急件管理")
        print("9. 演示数据加载")
        print("0. 退出系统")
        print("=" * 50)

    def input_with_validation(self, prompt: str, validator=None, error_msg: str = "输入无效"):
        """带验证的输入函数"""
        while True:
            try:
                value = input(prompt).strip()
                if not value:
                    print("输入不能为空！")
                    continue
                if validator and not validator(value):
                    print(error_msg)
                    continue
                return value
            except KeyboardInterrupt:
                print("\n操作已取消")
                return None

    def add_package(self):
        """包裹揽收"""
        print("\n" + "=" * 50)
        print("           包 裹 揽 收")
        print("=" * 50)

        # 输入快递单号
        tracking_id = self.input_with_validation(
            "请输入快递单号: ",
            lambda x: len(x) >= 4,
            "单号长度至少4位"
        )
        if not tracking_id:
            return

        # 输入收件人姓名
        receiver_name = self.input_with_validation("请输入收件人姓名: ")
        if not receiver_name:
            return

        # 输入联系电话
        phone = self.input_with_validation(
            "请输入联系电话: ",
            lambda x: len(x) >= 7 and x.replace('-', '').isdigit(),
            "请输入有效的电话号码"
        )
        if not phone:
            return

        # 输入重量
        while True:
            try:
                weight = float(input("请输入包裹重量(kg): ").strip())
                if weight <= 0:
                    print("重量必须大于0！")
                    continue
                if weight > 500:
                    print("重量不能超过500kg！")
                    continue
                break
            except ValueError:
                print("请输入有效的数字！")

        # 是否加急
        is_urgent = input("是否为加急件？(y/n, 默认n): ").strip().lower() == 'y'

        # 添加包裹
        self.manager.add_package(tracking_id, receiver_name, phone, weight, is_urgent)

    def update_status(self):
        """更新物流状态"""
        print("\n" + "=" * 50)
        print("        物 流 状 态 更 新")
        print("=" * 50)

        tracking_id = input("请输入快递单号: ").strip()
        package = self.manager.find_package(tracking_id)

        if not package:
            print(f"未找到快递单号：{tracking_id}")
            return

        print(f"\n包裹 {tracking_id} 当前状态: {package.get_status_text()}")
        print("\n可选状态:")

        # 显示可用的状态选项
        available_statuses = []
        for status_code in range(PackageStatus.RECEIVED, PackageStatus.ABNORMAL + 1):
            if status_code > package.status:
                available_statuses.append(status_code)
                print(f"{status_code + 1}. {PackageStatus.get_text(status_code)}")

        if not available_statuses:
            print("该包裹已到达最终状态，无法继续更新！")
            return

        try:
            choice = int(input("\n请选择新状态: ").strip())
            new_status = choice - 1

            if new_status not in available_statuses:
                print("无效的状态选择！")
                return

            self.manager.update_package_status(tracking_id, new_status)
        except ValueError:
            print("请输入有效的数字！")

    def query_by_tracking_id(self):
        """单号精确查询"""
        print("\n" + "=" * 50)
        print("         单 号 精 确 查 询")
        print("=" * 50)

        tracking_id = input("请输入快递单号: ").strip()
        package = self.manager.find_package(tracking_id)

        if not package:
            print(f"未找到快递单号：{tracking_id}")
            return

        self.display_package_detail(package)

    def display_package_detail(self, package: Package):
        """显示包裹详细信息"""
        print("\n" + "=" * 50)
        print("         包 裹 详 细 信 息")
        print("=" * 50)
        print(f"快递单号: {package.tracking_id}")
        print(f"收件人: {package.receiver_name}")
        print(f"联系电话: {package.phone}")
        print(f"包裹重量: {package.weight:.2f} kg")
        print(f"当前状态: {package.get_status_text()}")
        print(f"运费: ¥{package.shipping_fee}")
        print(f"加急件: {'是' if package.is_urgent else '否'}")
        print(f"取件码: {package.pickup_code}")
        print(f"创建时间: {package.create_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"物流轨迹: {package.get_trajectory()}")
        print(f"\n状态历史:")
        for status, time in package.status_history:
            print(f"  [{time.strftime('%Y-%m-%d %H:%M:%S')}] {PackageStatus.get_text(status)}")
        print("=" * 50)

    def query_by_phone(self):
        """手机号查询"""
        print("\n" + "=" * 50)
        print("         手 机 号 查 询")
        print("=" * 50)

        phone_suffix = self.input_with_validation(
            "请输入手机号后四位: ",
            lambda x: len(x) == 4 and x.isdigit(),
            "请输入4位数字"
        )
        if not phone_suffix:
            return

        results = self.manager.find_packages_by_phone(phone_suffix)

        if not results:
            print(f"\n未找到手机号后四位为 {phone_suffix} 的包裹！")
            return

        print(f"\n找到 {len(results)} 个包裹:")
        print("-" * 80)
        for i, package in enumerate(results, 1):
            print(f"{i}. {package}")
        print("-" * 80)

        # 询问是否查看详情
        if len(results) == 1 or input("\n是否查看详情？(y/n): ").strip().lower() == 'y':
            if len(results) == 1:
                self.display_package_detail(results[0])
            else:
                try:
                    choice = int(input("请选择包裹序号: ").strip())
                    if 1 <= choice <= len(results):
                        self.display_package_detail(results[choice - 1])
                    else:
                        print("无效的序号！")
                except ValueError:
                    print("请输入有效的数字！")

    def delete_signed_packages(self):
        """清理已签收包裹"""
        print("\n" + "=" * 50)
        print("       清 理 已 签 收 包 裹")
        print("=" * 50)

        # 显示将要删除的包裹
        signed_packages = [p for p in self.manager.packages
                           if p.status == PackageStatus.SIGNED]

        if not signed_packages:
            print("当前没有已签收的包裹！")
            return

        print(f"找到 {len(signed_packages)} 个已签收包裹：")
        for p in signed_packages:
            print(f"  - {p}")

        confirm = input(f"\n确认删除这些包裹？(y/n): ").strip().lower()
        if confirm != 'y':
            print("操作已取消")
            return

        deleted_count = self.manager.delete_signed_packages()
        print(f"清理完成！共删除 {deleted_count} 个已签收包裹")
        print(f"当前系统中包裹数量: {len(self.manager.packages)}")

    def list_all_packages(self):
        """列表显示所有包裹"""
        print("\n" + "=" * 50)
        print("     包 裹 列 表（按运费降序）")
        print("=" * 50)

        if not self.manager.packages:
            print("系统中暂无包裹！")
            return

        sorted_packages = self.manager.get_packages_sorted_by_fee()

        # 打印表头
        header = f"{'快递单号':<15} {'收件人':<8} {'电话':<12} {'重量':<8} {'状态':<10} {'运费':<8} {'加急':<6} {'取件码':<8}"
        print(header)
        print("-" * len(header))

        for package in sorted_packages:
            print(f"{package.tracking_id:<15} "
                  f"{package.receiver_name:<8} "
                  f"{package.phone:<12} "
                  f"{package.weight:<8.2f} "
                  f"{package.get_status_text():<10} "
                  f"¥{package.shipping_fee:<7.2f} "
                  f"{'是' if package.is_urgent else '否':<6} "
                  f"{package.pickup_code:<8}")

        print("-" * len(header))
        print(f"总计: {len(self.manager.packages)} 个包裹")

    def display_statistics(self):
        """数据统计"""
        print("\n" + "=" * 50)
        print("           数 据 统 计")
        print("=" * 50)

        stats = self.manager.get_statistics()

        print(f"\n包裹总数: {stats['total']}")
        print(f"异常/滞留包裹: {stats['abnormal']}")
        print(f"预估总运费: ¥{stats['total_fee']}")

        print("\n各状态包裹统计:")
        for status_code in range(PackageStatus.RECEIVED, PackageStatus.ABNORMAL + 1):
            count = stats['status_count'][status_code]
            status_text = PackageStatus.get_text(status_code)
            percentage = (count / stats['total'] * 100) if stats['total'] > 0 else 0
            print(f"  {status_text}: {count} ({percentage:.1f}%)")

    def urgent_package_management(self):
        """加急件管理"""
        print("\n" + "=" * 50)
        print("         加 急 件 管 理")
        print("=" * 50)
        print("1. 查看所有加急件")
        print("2. 将包裹标记为加急件")
        print("0. 返回主菜单")

        choice = input("\n请选择: ").strip()

        if choice == '1':
            self.show_urgent_packages()
        elif choice == '2':
            self.mark_package_urgent()

    def show_urgent_packages(self):
        """显示所有加急件"""
        urgent_packages = self.manager.get_urgent_packages()

        if not urgent_packages:
            print("\n暂无加急件！")
            return

        print(f"\n加急件列表 (共{len(urgent_packages)}个):")
        print("-" * 60)
        for package in urgent_packages:
            print(f"单号: {package.tracking_id}")
            print(f"  收件人: {package.receiver_name}")
            print(f"  状态: {package.get_status_text()}")
            print(f"  运费: ¥{package.shipping_fee}")
            print(f"  取件码: {package.pickup_code}")
            print("-" * 60)

    def mark_package_urgent(self):
        """标记包裹为加急件"""
        tracking_id = input("请输入要标记为加急件的快递单号: ").strip()
        self.manager.mark_as_urgent(tracking_id)

    def load_demo_data(self):
        """加载演示数据"""
        demo_packages = [
            ("SF1234567890", "张三", "13812345678", 2.5, False),
            ("YT0987654321", "李四", "13998765432", 0.8, True),
            ("ZT1122334455", "王五", "13611223344", 5.0, False),
            ("YD5566778899", "赵六", "13755667788", 1.2, True),
            ("DB9988776655", "孙七", "13599887766", 3.7, False),
        ]

        print("\n正在加载演示数据...")
        for tracking_id, name, phone, weight, is_urgent in demo_packages:
            self.manager.add_package(tracking_id, name, phone, weight, is_urgent)

        # 更新部分包裹状态以展示不同场景
        self.manager.update_package_status("SF1234567890", PackageStatus.TRANSIT)
        self.manager.update_package_status("SF1234567890", PackageStatus.DELIVERING)
        self.manager.update_package_status("YT0987654321", PackageStatus.TRANSIT)
        self.manager.update_package_status("ZT1122334455", PackageStatus.TRANSIT)
        self.manager.update_package_status("ZT1122334455", PackageStatus.DELIVERING)
        self.manager.update_package_status("ZT1122334455", PackageStatus.SIGNED)

        # 设置一个异常状态
        package = self.manager.find_package("DB9988776655")
        if package:
            package.update_status(PackageStatus.TRANSIT)
            package.update_status(PackageStatus.ABNORMAL)

        print(f"\n演示数据加载完成！共加载 {len(demo_packages)} 个包裹")

    def run(self):
        """运行系统"""
        while True:
            self.clear_screen()
            self.print_header()
            self.print_menu()

            try:
                choice = input("\n请输入您的选择: ").strip()

                if choice == '1':
                    self.add_package()
                elif choice == '2':
                    self.update_status()
                elif choice == '3':
                    self.query_by_tracking_id()
                elif choice == '4':
                    self.query_by_phone()
                elif choice == '5':
                    self.delete_signed_packages()
                elif choice == '6':
                    self.list_all_packages()
                elif choice == '7':
                    self.display_statistics()
                elif choice == '8':
                    self.urgent_package_management()
                elif choice == '9':
                    self.load_demo_data()
                elif choice == '0':
                    print("\n感谢使用物流快递包裹追踪管理系统！")
                    print("再见！")
                    break
                else:
                    print("无效选择，请重新输入！")

                if choice != '0':
                    input("\n按Enter键继续...")

            except KeyboardInterrupt:
                print("\n\n系统已强制退出")
                break
            except Exception as e:
                print(f"\n系统错误：{e}")
                input("按Enter键继续...")


def main():
    """主函数"""
    system = PackageSystem()
    system.run()


if __name__ == "__main__":
    main()