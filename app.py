import streamlit as st
import pandas as pd
import plotly.express as px

# 1. 페이지 설정 (위젯 모드 최적화)
st.set_page_config(
    page_title="고배당 위젯", 
    page_icon="💰", 
    layout="centered",
    initial_sidebar_state="collapsed" # 위젯 화면을 위해 기본적으로 사이드바 접음
)

# 2. 기본 종목 데이터
DEFAULT_STOCKS = {
    "JEPQ": {"name": "JPMorgan Nasdaq", "price": 54.50, "yield": 0.092, "freq": "매월", "target": 0.30},
    "MAIN": {"name": "Main Street Cap", "price": 48.00, "yield": 0.062, "freq": "매월", "target": 0.20},
    "VZ":   {"name": "Verizon Comm.", "price": 41.50, "yield": 0.065, "freq": "1,4,7,10월", "target": 0.15},
    "ARCC": {"name": "Ares Capital", "price": 21.00, "yield": 0.091, "freq": "2,5,8,11월", "target": 0.15},
    "MO":   {"name": "Altria Group", "price": 45.00, "yield": 0.087, "freq": "3,6,9,12월", "target": 0.20},
}

# 3. 커스텀 CSS (3x2 위젯 가시성 극대화 및 시원한 카드 스타일)
st.markdown("""
    <style>
        /* 위젯 여백 최소화 */
        .block-container { padding-top: 0.8rem; padding-bottom: 0.8rem; padding-left: 0.6rem; padding-right: 0.6rem; }
        
        /* 상단 상태바 디자인 */
        .status-box {
            background-color: #1E293B;
            color: white;
            padding: 10px;
            border-radius: 10px;
            text-align: center;
            margin-bottom: 8px;
            border: 1px solid #334155;
        }
        .status-title { font-size: 11px; opacity: 0.7; margin-bottom: 2px; }
        .status-value { font-size: 16px; font-weight: bold; color: #38BDF8; }
        
        /* 매수 종목 카드 디자인 */
        .buy-card {
            background-color: #F8FAFC;
            border-left: 5px solid #2563EB;
            padding: 8px 12px;
            margin-bottom: 6px;
            border-radius: 6px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        }
        .buy-ticker { font-size: 15px; font-weight: bold; color: #0F172A; }
        .buy-qty { font-size: 15px; font-weight: bold; color: #2563EB; }
    </style>
""", unsafe_allow_html=True)

# 4. 사이드바 설정 (보유 수량 및 환경 설정)
st.sidebar.header("⚙️ 환경 설정")
exchange_rate = st.sidebar.number_input("환율 (KRW)", value=1380, step=10)
monthly_budget_krw = st.sidebar.number_input("월 적립금 (원)", value=150000, step=10000)
monthly_budget_usd = monthly_budget_krw / exchange_rate

st.sidebar.markdown("---")
st.sidebar.header("📦 보유 주식 입력")
user_holdings = {}
for ticker in DEFAULT_STOCKS:
    user_holdings[ticker] = st.sidebar.number_input(f"{ticker} (주)", min_value=0, value=0, step=1)

# 자산 및 배당금 로직 계산
total_val_usd = sum(user_holdings[t] * DEFAULT_STOCKS[t]["price"] for t in DEFAULT_STOCKS)
total_annual_div_usd = sum(user_holdings[t] * DEFAULT_STOCKS[t]["price"] * DEFAULT_STOCKS[t]["yield"] for t in DEFAULT_STOCKS)
monthly_div_krw = int((total_annual_div_usd * 0.846 / 12) * exchange_rate)

# 이번 달 매수 종목 계산
gaps = {}
for t, info in DEFAULT_STOCKS.items():
    curr_val = user_holdings[t] * info["price"]
    target_val = (total_val_usd + monthly_budget_usd) * info["target"]
    gaps[t] = target_val - curr_val

sorted_gaps = sorted(gaps.items(), key=lambda x: x[1], reverse=True)
buy_orders = {t: 0 for t in DEFAULT_STOCKS}
temp_budget = monthly_budget_usd

for t, _ in sorted_gaps:
    price = DEFAULT_STOCKS[t]["price"]
    if temp_budget >= price:
        count = int(temp_budget // price)
        buy_orders[t] = count
        temp_budget -= count * price

# --- 메인 탭 구성 ---
tab_widget, tab_full = st.tabs(["📱 3x2 위젯 뷰", "📊 상세 리포트"])

# === TAB 1: 3x2 위젯 전용 뷰 ===
with tab_widget:
    # 1. 상단 상태바 (총 자산 & 세후 월 예상 배당금)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"""
            <div class="status-box">
                <div class="status-title">총 자산 (원)</div>
                <div class="status-value">{int(total_val_usd * exchange_rate):,}원</div>
            </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
            <div class="status-box">
                <div class="status-title">월 예상 배당 (세후)</div>
                <div class="status-value">{monthly_div_krw:,}원</div>
            </div>
        """, unsafe_allow_html=True)

    # 2. 이번 달 매수 추천
    st.markdown("##### 🛒 이번 달 매수 추천")
    
    has_buy = False
    for t, count in buy_orders.items():
        if count > 0:
            has_buy = True
            price_usd = count * DEFAULT_STOCKS[t]["price"]
            st.markdown(f"""
                <div class="buy-card">
                    <div>
                        <span class="buy-ticker">{t}</span>
                        <span style="font-size:11px; color:#64748B; margin-left:4px;">(${DEFAULT_STOCKS[t]['price']})</span>
                    </div>
                    <div class="buy-qty">+{count}주 <span style="font-size:11px; font-weight:normal; color:#475569;">(${price_usd:.1f})</span></div>
                </div>
            """, unsafe_allow_html=True)
            
    if not has_buy:
        st.info("이번 달은 잔액 부족으로 이월됩니다.")
        
    # 하단 잔액
    st.caption(f"💵 이월 예수금: **${temp_budget:.2f}** ({int(temp_budget*exchange_rate):,}원)")

# === TAB 2: 전체 상세 리포트 ===
with tab_full:
    st.subheader("📊 상세 자산 및 보유 수량")
    
    df_data = []
    for t, qty in user_holdings.items():
        val = qty * DEFAULT_STOCKS[t]["price"]
        df_data.append({
            "티커": t,
            "수량": f"{qty}주",
            "평가금액": f"{int(val * exchange_rate):,}원",
            "배당률": f"{DEFAULT_STOCKS[t]['yield']*100:.1f}%"
        })
    st.table(pd.DataFrame(df_data))
