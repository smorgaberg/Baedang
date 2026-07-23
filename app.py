import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

# 1. 페이지 기본 설정 (모바일 최적화)
st.set_page_config(
    page_title="고배당 포트폴리오 매니저", 
    page_icon="💰", 
    layout="centered"
)

st.title("💰 고배당 월배당 매니저")
st.caption("현재 주가 및 보유 주식 기반 월별 매수 가이드")

# 2. 기본 종목 데이터
DEFAULT_STOCKS = {
    "JEPQ": {"name": "JPMorgan Nasdaq Equity", "price": 54.50, "yield": 0.092, "freq": "매월", "months": list(range(1, 13)), "target": 0.30},
    "MAIN": {"name": "Main Street Capital", "price": 48.00, "yield": 0.062, "freq": "매월", "months": list(range(1, 13)), "target": 0.20},
    "VZ":   {"name": "Verizon Communications", "price": 41.50, "yield": 0.065, "freq": "1,4,7,10월", "months": [1, 4, 7, 10], "target": 0.15},
    "ARCC": {"name": "Ares Capital Corp", "price": 21.00, "yield": 0.091, "freq": "2,5,8,11월", "months": [2, 5, 8, 11], "target": 0.15},
    "MO":   {"name": "Altria Group Inc.", "price": 45.00, "yield": 0.087, "freq": "3,6,9,12월", "months": [3, 6, 9, 12], "target": 0.20},
}

# 사이드바 설정
st.sidebar.header("⚙️ 환경 설정")
exchange_rate = st.sidebar.number_input("환율 (KRW/USD)", value=1380, step=10)
monthly_budget_krw = st.sidebar.number_input("월 적립 매수금 (원)", value=150000, step=10000)
monthly_budget_usd = monthly_budget_krw / exchange_rate

st.sidebar.markdown("---")
st.sidebar.header("📦 보유 주식 입력")

user_holdings = {}
for ticker, data in DEFAULT_STOCKS.items():
    user_holdings[ticker] = st.sidebar.number_input(f"{ticker} 보유 수량(주)", min_value=0, value=0, step=1)

# 메인 탭
tab1, tab2, tab3 = st.tabs(["📊 자산 현황", "🛒 이번 달 매수", "📈 20년 시뮬"])

# TAB 1: 자산 현황
with tab1:
    st.subheader("📌 내 포트폴리오 요약")
    
    total_val_usd = 0
    total_annual_div_usd = 0
    portfolio_data = []
    
    for ticker, qty in user_holdings.items():
        info = DEFAULT_STOCKS[ticker]
        val_usd = qty * info["price"]
        annual_div = val_usd * info["yield"]
        total_val_usd += val_usd
        total_annual_div_usd += annual_div
        
        portfolio_data.append({
            "티커": ticker,
            "수량": f"{qty}주",
            "평가금액(원)": int(val_usd * exchange_rate),
            "배당률": f"{info['yield']*100:.1f}%"
        })
        
    df_portfolio = pd.DataFrame(portfolio_data)
    
    st.metric("총 평가 자산", f"{int(total_val_usd * exchange_rate):,} 원")
    
    c1, c2 = st.columns(2)
    c1.metric("연간 세전 배당", f"${total_annual_div_usd:,.2f}")
    c2.metric("월평균 세후 배당", f"{int((total_annual_div_usd * 0.846 / 12) * exchange_rate):,} 원")
    
    st.markdown("---")
    st.dataframe(df_portfolio, use_container_width=True, hide_index=True)
    
    if total_val_usd > 0:
        monthly_divs = [0] * 12
        for ticker, qty in user_holdings.items():
            info = DEFAULT_STOCKS[ticker]
            for m in info["months"]:
                if info["freq"] == "매월":
                    monthly_divs[m-1] += (qty * info["price"] * info["yield"]) / 12
                else:
                    monthly_divs[m-1] += (qty * info["price"] * info["yield"]) / 4
                    
        df_monthly_div = pd.DataFrame({
            "월": [f"{m}월" for m in range(1, 13)],
            "배당금(원)": [d * exchange_rate * 0.846 for d in monthly_divs]
        })
        fig_bar = px.bar(df_monthly_div, x='월', y='배당금(원)', title='월별 예상 세후 배당금')
        st.plotly_chart(fig_bar, use_container_width=True)

# TAB 2: 이번 달 매수 추천
with tab2:
    st.subheader("🛒 이번 달 추천 매수")
    st.write(f"예산: **{monthly_budget_krw:,} 원** 기준")
    
    gaps = {}
    for ticker, info in DEFAULT_STOCKS.items():
        curr_val = user_holdings[ticker] * info["price"]
        target_val = (total_val_usd + monthly_budget_usd) * info["target"]
        gaps[ticker] = target_val - curr_val
        
    sorted_gaps = sorted(gaps.items(), key=lambda x: x[1], reverse=True)
    
    buy_orders = {t: 0 for t in DEFAULT_STOCKS}
    temp_budget = monthly_budget_usd
    
    for ticker, _ in sorted_gaps:
        price = DEFAULT_STOCKS[ticker]["price"]
        if temp_budget >= price:
            count = int(temp_budget // price)
            buy_orders[ticker] = count
            temp_budget -= count * price
            
    buy_list = []
    for ticker, count in buy_orders.items():
        if count > 0:
            buy_list.append({"티커": ticker, "매수 수량": f"{count} 주", "금액": f"${count * DEFAULT_STOCKS[ticker]['price']:.2f}"})
            
    if buy_list:
        st.table(pd.DataFrame(buy_list))
    else:
        st.info("예산이 부족하여 이번 달에는 매수할 수 있는 주식이 없습니다.")
        
    st.caption(f"💡 이월 잔여 예수금: ${temp_budget:.2f}")

# TAB 3: 20년 복리 시뮬레이션
with tab3:
    st.subheader("📈 20년 복리 성장 시뮬레이션")
    years = st.slider("투자 기간 (년)", 5, 30, 20)
    
    asset_history = []
    div_history = []
    current_asset = total_val_usd
    
    for m in range(1, years * 12 + 1):
        current_asset += monthly_budget_usd
        current_asset += current_asset * (0.082 / 12)
        current_asset *= (1 + 0.03 / 12)
        
        if m % 12 == 0:
            asset_history.append(current_asset * exchange_rate)
            div_history.append((current_asset * 0.082 * 0.846 / 12) * exchange_rate)
            
    df_sim = pd.DataFrame({
        "경과년수": [f"{y}년" for y in range(1, years + 1)],
        "예상 월배당(세후)": div_history
    })
    
    fig_sim = px.line(df_sim, x='경과년수', y='예상 월배당(세후)', markers=True)
    fig_sim.add_hline(y=500000, line_dash="dash", line_color="red", annotation_text="목표: 월 50만")
    st.plotly_chart(fig_sim, use_container_width=True)
