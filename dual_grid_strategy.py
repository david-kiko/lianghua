#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
双网格定投策略 - 自动化投资配置程序

功能:
1. 自动获取沪深300指数和国债收益率数据
2. 计算风险溢价
3. 根据策略规则计算仓位配置
4. 生成投资方案报告

作者: 李大巍
创建时间: 2026-02-12
"""

import akshare as ak
import json
import os
from datetime import datetime
from typing import Dict, Tuple


class DualGridStrategy:
    """双网格定投策略类"""

    def __init__(self, config_path: str = None):
        """
        初始化策略

        Args:
            config_path: 配置文件路径
        """
        self.config = self._load_config(config_path) if config_path else self._default_config()

    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            "hs300_etf_code": "510300",
            "hs300_etf_name": "华泰柏瑞沪深300 ETF",
            "bond_etf_code": "511010",
            "bond_etf_name": "国泰上证5年期国债ETF",
            "total_units": 10,
            "unit_change": 0.5,
            "risk_premium_center": 0.0,
            "bond_multiplier": 1.5,
            "max_stock_ratio": 1.0,
            "min_stock_ratio": 0.0
        }

    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"配置文件 {config_path} 不存在，使用默认配置")
            return self._default_config()

    def get_hs300_data(self) -> Tuple[float, float]:
        """
        获取沪深300指数数据

        Returns:
            (市盈率, 盈利收益率)
        """
        try:
            df = ak.stock_zh_index_value_csindex(symbol='000300')
            latest = df.tail(1)
            pe_ttm = float(latest['市盈率1'].values[0])
            earning_yield = (1 / pe_ttm) * 100
            return pe_ttm, earning_yield
        except Exception as e:
            raise Exception(f"获取沪深300数据失败: {e}")

    def get_bond_yield(self) -> float:
        """
        获取10年期国债收益率

        Returns:
            10年期国债收益率(%)
        """
        try:
            df = ak.bond_zh_us_rate()
            latest = df.tail(1)
            bond_yield = float(latest['中国国债收益率10年'].values[0])
            return bond_yield
        except Exception as e:
            raise Exception(f"获取国债收益率失败: {e}")

    def calculate_risk_premium(self, earning_yield: float, bond_yield: float) -> float:
        """
        计算风险溢价

        Args:
            earning_yield: 盈利收益率
            bond_yield: 国债收益率

        Returns:
            风险溢价
        """
        return earning_yield - self.config['bond_multiplier'] * bond_yield

    def calculate_position(self, risk_premium: float) -> Tuple[int, int, float, float]:
        """
        计算仓位配置

        Args:
            risk_premium: 风险溢价

        Returns:
            (沪深300份数, 国债份数, 沪深300比例, 国债比例)
        """
        total_units = self.config['total_units']
        unit_change = self.config['unit_change']
        center = self.config['risk_premium_center']

        # 计算偏离
        deviation = risk_premium - center

        # 计算沪深300份数
        hs300_units = int(deviation / unit_change)
        hs300_units = max(0, min(total_units, hs300_units))

        # 计算国债份数
        bond_units = total_units - hs300_units

        # 计算比例
        hs300_ratio = hs300_units / total_units
        bond_ratio = bond_units / total_units

        return hs300_units, bond_units, hs300_ratio, bond_ratio

    def generate_allocation(self, capital: float) -> Dict:
        """
        生成投资配置方案

        Args:
            capital: 投资金额

        Returns:
            配置方案字典
        """
        # 获取市场数据
        print("正在获取市场数据...")
        pe_ttm, earning_yield = self.get_hs300_data()
        bond_yield = self.get_bond_yield()

        # 计算风险溢价
        risk_premium = self.calculate_risk_premium(earning_yield, bond_yield)

        # 计算仓位
        hs300_units, bond_units, hs300_ratio, bond_ratio = self.calculate_position(risk_premium)

        # 计算金额
        hs300_amount = capital * hs300_ratio
        bond_amount = capital * bond_ratio

        # 生成报告
        result = {
            "生成时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "市场数据": {
                "沪深300市盈率": pe_ttm,
                "沪深300盈利收益率": round(earning_yield, 2),
                "10年期国债收益率": round(bond_yield, 4),
                "风险溢价": round(risk_premium, 2)
            },
            "仓位配置": {
                "沪深300份数": hs300_units,
                "国债份数": bond_units,
                "沪深300比例": round(hs300_ratio * 100, 0),
                "国债比例": round(bond_ratio * 100, 0)
            },
            "投资方案": {
                "总金额": capital,
                "沪深300": {
                    "代码": self.config['hs300_etf_code'],
                    "名称": self.config['hs300_etf_name'],
                    "金额": round(hs300_amount, 2),
                    "比例": round(hs300_ratio * 100, 0)
                },
                "国债": {
                    "代码": self.config['bond_etf_code'],
                    "名称": self.config['bond_etf_name'],
                    "金额": round(bond_amount, 2),
                    "比例": round(bond_ratio * 100, 0)
                }
            }
        }

        return result

    def print_report(self, result: Dict):
        """
        打印配置报告

        Args:
            result: 配置结果字典
        """
        print("\n" + "=" * 70)
        print("双网格定投策略 - 投资配置方案".center(70))
        print("=" * 70)

        print(f"\n生成时间: {result['生成时间']}")

        print("\n【市场数据】")
        md = result['市场数据']
        print(f"  沪深300市盈率(TTM): {md['沪深300市盈率']}")
        print(f"  沪深300盈利收益率: {md['沪深300盈利收益率']}%")
        print(f"  10年期国债收益率: {md['10年期国债收益率']}%")
        print(f"  风险溢价: {md['风险溢价']}%")

        print("\n【仓位配置】")
        pc = result['仓位配置']
        print(f"  沪深300 ETF: {pc['沪深300份数']}份 ({pc['沪深300比例']:.0f}%)")
        print(f"  国债 ETF:    {pc['国债份数']}份 ({pc['国债比例']:.0f}%)")

        print("\n【投资方案】")
        ip = result['投资方案']
        print(f"  总金额: {ip['总金额']:,.0f}元")
        print(f"\n  买入 {ip['沪深300']['代码']} ({ip['沪深300']['名称']})")
        print(f"       金额: {ip['沪深300']['金额']:,.2f}元 ({ip['沪深300']['比例']:.0f}%)")
        print(f"\n  买入 {ip['国债']['代码']} ({ip['国债']['名称']})")
        print(f"       金额: {ip['国债']['金额']:,.2f}元 ({ip['国债']['比例']:.0f}%)")

        print("\n【策略解读】")
        risk_premium = md['风险溢价']
        if risk_premium > 0:
            print(f"  当前风险溢价为 +{risk_premium}%, 表明股票相对便宜")
            print(f"  策略判断: 适合加仓股票资产")
        else:
            print(f"  当前风险溢价为 {risk_premium}%, 表明股票相对昂贵")
            print(f"  策略判断: 应该减仓股票资产")

        print("\n" + "=" * 70)

    def save_report(self, result: Dict, output_path: str):
        """
        保存配置报告

        Args:
            result: 配置结果字典
            output_path: 输出文件路径
        """
        # 确保目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n配置方案已保存到: {output_path}")


def main():
    """主函数"""
    print("欢迎使用双网格定投策略程序")
    print("-" * 70)

    # 初始化策略
    strategy = DualGridStrategy()

    # 结果输出目录
    output_dir = "results"

    # 获取用户输入
    while True:
        try:
            capital = float(input("\n请输入投资金额(元): "))
            if capital <= 0:
                print("投资金额必须大于0，请重新输入")
                continue
            break
        except ValueError:
            print("输入无效，请输入数字")

    try:
        # 生成配置方案
        result = strategy.generate_allocation(capital)

        # 打印报告
        strategy.print_report(result)

        # 自动保存到results目录，以日期命名
        date_str = datetime.now().strftime("%Y-%m-%d")
        output_path = os.path.join(output_dir, f"{date_str}.json")
        strategy.save_report(result, output_path)

    except Exception as e:
        print(f"\n错误: {e}")
        print("程序执行失败，请检查网络连接或稍后重试")


if __name__ == "__main__":
    main()
