"""
E-commerce Metrics - Deterministic Calculations

These functions provide exact formulas for business metrics.
Agents should call these tools rather than generate their own calculations.
"""

def calculate_gross_margin(revenue: float, cost_of_goods_sold: float) -> float:
    """
    Calculate gross margin percentage.
    Formula: ((Revenue - COGS) / Revenue) * 100
    """
    if revenue == 0:
        return 0.0
    return round(((revenue - cost_of_goods_sold) / revenue) * 100, 2)


def calculate_net_profit(revenue: float, total_expenses: float) -> float:
    """
    Calculate net profit.
    Formula: Revenue - Total Expenses
    """
    return round(revenue - total_expenses, 2)


def calculate_acos(ad_spend: float, ad_sales: float) -> float:
    """
    Calculate Advertising Cost of Sales (ACoS).
    Formula: (Ad Spend / Ad Sales) * 100
    Common Amazon metric.
    """
    if ad_sales == 0:
        return 0.0
    return round((ad_spend / ad_sales) * 100, 2)


def calculate_roas(ad_sales: float, ad_spend: float) -> float:
    """
    Calculate Return on Ad Spend (ROAS).
    Formula: Ad Sales / Ad Spend
    """
    if ad_spend == 0:
        return 0.0
    return round(ad_sales / ad_spend, 2)


def calculate_conversion_rate(orders: int, sessions: int) -> float:
    """
    Calculate conversion rate percentage.
    Formula: (Orders / Sessions) * 100
    """
    if sessions == 0:
        return 0.0
    return round((orders / sessions) * 100, 2)


def calculate_sales_growth(current_period: float, previous_period: float) -> float:
    """
    Calculate sales growth percentage.
    Formula: ((Current - Previous) / Previous) * 100
    """
    if previous_period == 0:
        return 0.0 if current_period == 0 else 100.0
    return round(((current_period - previous_period) / previous_period) * 100, 2)


def calculate_inventory_turnover(cogs: float, average_inventory: float) -> float:
    """
    Calculate inventory turnover ratio.
    Formula: COGS / Average Inventory
    """
    if average_inventory == 0:
        return 0.0
    return round(cogs / average_inventory, 2)
