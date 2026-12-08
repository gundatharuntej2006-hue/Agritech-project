## 1. Introduction

<!-- Writer: Role B (Tharun). Source: literature (Chapter 2, references.md). No results here. -->

### 1.1 Motivation

Agriculture employs a large share of India's workforce, and most of its cropped area depends on the
monsoon. A season that is a little hotter, or a monsoon that arrives late or ends early, changes what a
district harvests. Global and Indian studies have already linked rising temperatures to lower wheat and
rice yields [4, 5, 6, 23], and the IPCC projects further warming over South Asia during this century [14].
Planners therefore need to know **which crops and which districts lose the most when seasons become
warmer or drier**, not just national averages.

District yield statistics, however, mix two very different signals. Most of the change in a district's
yield over two decades comes from technology: new varieties, irrigation, fertiliser and mechanisation. Only
the year-to-year deviation around that trend carries the weather signal. A model that predicts the yield
*level* directly can look very accurate simply because it learns where high-yield districts are, while
saying little about weather [3]. This project is built around separating the two signals and measuring
the weather part honestly.

### 1.2 Environmental relevance

The project contributes to three targets of the UN Sustainable Development Goals [21]:

- **SDG 2.4 - sustainable food production:** knowing which crop-district combinations are most sensitive
  to heat and drought supports crop choice, sowing dates and irrigation planning that keep production
  resilient.
- **SDG 13.1 - resilience and adaptive capacity to climate hazards:** the district vulnerability ranking
  and the drought-year analysis show where adaptation effort would protect the most production.
- **SDG 13.3 - awareness and capacity on climate change:** the web application lets a user change a past
  season's temperature and rainfall and see the model's estimate, with a warning when the change goes
  beyond the weather the model was trained on.

### 1.3 What this project delivers

1. A reproducible data pipeline that turns raw government crop statistics, NASA POWER daily weather and
   IMD gridded rainfall and temperature into a clean district-crop-season-year panel.
2. A two-stage model (trend, then weather anomaly), evaluated on years it never saw, with a
   confidence interval, an ablation, a spatial-resolution comparison and leave-one-year-out tests.
3. Climate-impact insights: warming and rainfall scenarios, a district vulnerability ranking and map, crop
   response curves and a drought-year check.
4. A web application (FastAPI backend and React frontend) and an independent audit script that
   recomputes every number reported here.

### 1.4 Organisation of the report

Chapter 2 reviews related work and the gaps this project addresses. Chapter 3 states the problem and
objectives. Chapter 4 describes the data and method, Chapter 5 presents model results (5.1), climate
impact results (5.2) and the software and its verification (5.3). Chapter 6 discusses outcomes,
limitations and remaining work.
