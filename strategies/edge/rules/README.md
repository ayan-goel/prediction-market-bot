# Historical strategies

One folder per tested rule. Each contains its results and links to the shared implementation, tests and data notes.

| Rule | Evidence | Holdout verdict |
| --- | --- | --- |
| [Absorption](absorption) | paper | Closed trades did not cover costs on holdout. |
| [Book Fade](book_fade) | paper | Closed trades did not cover costs on holdout. |
| [Book Flow](book_flow) | paper | Closed trades did not cover costs on holdout. |
| [Book Follow](book_follow) | paper | Closed trades did not cover costs on holdout. |
| [Busy Jump Follow](busy_jump_follow) | paper | Closed trades did not cover costs on holdout. |
| [Cross Game K](cross_game_k) | conditional | Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit. |
| [Cross Game P](cross_game_p) | conditional | Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit. |
| [Cross Half Spread K](cross_half_spread_k) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Cross Half Spread P](cross_half_spread_p) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Cross Half Total K](cross_half_total_k) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Cross Half Total P](cross_half_total_p) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Cross Spread K](cross_spread_k) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Cross Spread P](cross_spread_p) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Cross Team Total K](cross_team_total_k) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Cross Team Total P](cross_team_total_p) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Cross Total K](cross_total_k) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Cross Total P](cross_total_p) | conditional | Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit. |
| [Crossed Book](crossed_book) | diagnostic | Same-book crosses cannot count as independent trades. |
| [Earlier](earlier) | paper | Closed trades did not cover costs on holdout. |
| [Extreme Favorite](extreme_favorite) | paper | Closed trades did not cover costs on holdout. |
| [Extreme Favorite  Deep](extreme_favorite__deep) | paper | Closed trades did not cover costs on holdout. |
| [Extreme Favorite  Tight](extreme_favorite__tight) | paper | Closed trades did not cover costs on holdout. |
| [Extreme Short](extreme_short) | paper | Closed trades did not cover costs on holdout. |
| [Fade Favorite](fade_favorite) | paper | Closed trades did not cover costs on holdout. |
| [Favorite](favorite) | paper | Open exposure could erase the closed profit. |
| [Favorite  Deep](favorite__deep) | paper | Open exposure could erase the closed profit. |
| [Favorite  Tight](favorite__tight) | paper | Closed trades did not cover costs on holdout. |
| [Five Min Fade](five_min_fade) | paper | Closed trades did not cover costs on holdout. |
| [Five Min Follow](five_min_follow) | paper | Closed trades did not cover costs on holdout. |
| [Flow Afternoon](flow_afternoon) | paper | No qualifying holdout fill. |
| [Flow Evening](flow_evening) | paper | Closed trades did not cover costs on holdout. |
| [Flow Fade](flow_fade) | paper | Closed trades did not cover costs on holdout. |
| [Flow Follow](flow_follow) | paper | Closed trades did not cover costs on holdout. |
| [Flow Holiday](flow_holiday) | paper | No qualifying holdout fill. |
| [Flow Overnight](flow_overnight) | paper | No qualifying holdout fill. |
| [Flow Post Fomc](flow_post_fomc) | paper | No qualifying holdout fill. |
| [Flow Pre Fomc](flow_pre_fomc) | paper | No qualifying holdout fill. |
| [Flow Weekend](flow_weekend) | paper | No qualifying holdout fill. |
| [Gap K Make](gap_k_make) | paper | Closed trades did not cover costs on holdout. |
| [Gap K Take](gap_k_take) | paper | Closed trades did not cover costs on holdout. |
| [Gap P Make](gap_p_make) | paper | No qualifying holdout fill. |
| [Gap P Take](gap_p_take) | paper | Closed trades did not cover costs on holdout. |
| [Jump Fade](jump_fade) | paper | Closed trades did not cover costs on holdout. |
| [Jump Follow](jump_follow) | paper | Closed trades did not cover costs on holdout. |
| [Kalshi Book](kalshi_book) | paper | Closed trades did not cover costs on holdout. |
| [Kalshi Buy Favorite 90 All](kalshi_buy_favorite_90_all) | history | Indicative prices only. No depth evidence. |
| [Kalshi Buy Favorite 90 Earlier](kalshi_buy_favorite_90_earlier) | history | Indicative prices only. No depth evidence. |
| [Kalshi Buy Favorite 90 Last Hour](kalshi_buy_favorite_90_last_hour) | history | Indicative prices only. No depth evidence. |
| [Kalshi Buy Favorite 95 All](kalshi_buy_favorite_95_all) | history | Indicative prices only. No depth evidence. |
| [Kalshi Buy Favorite 95 Earlier](kalshi_buy_favorite_95_earlier) | history | Indicative prices only. No depth evidence. |
| [Kalshi Buy Favorite 95 Last Hour](kalshi_buy_favorite_95_last_hour) | history | Indicative prices only. No depth evidence. |
| [Kalshi Fade Favorite 90 All](kalshi_fade_favorite_90_all) | history | Indicative prices only. No depth evidence. |
| [Kalshi Fade Favorite 90 Earlier](kalshi_fade_favorite_90_earlier) | history | Indicative prices only. No depth evidence. |
| [Kalshi Fade Favorite 90 Last Hour](kalshi_fade_favorite_90_last_hour) | history | Indicative prices only. No depth evidence. |
| [Kalshi Fade Favorite 95 All](kalshi_fade_favorite_95_all) | history | Indicative prices only. No depth evidence. |
| [Kalshi Fade Favorite 95 Earlier](kalshi_fade_favorite_95_earlier) | history | Indicative prices only. No depth evidence. |
| [Kalshi Fade Favorite 95 Last Hour](kalshi_fade_favorite_95_last_hour) | history | Indicative prices only. No depth evidence. |
| [Kalshi Favorite](kalshi_favorite) | paper | Closed trades did not cover costs on holdout. |
| [Kalshi Sell Longshot 10 All](kalshi_sell_longshot_10_all) | history | Indicative prices only. No depth evidence. |
| [Kalshi Sell Longshot 10 Earlier](kalshi_sell_longshot_10_earlier) | history | Indicative prices only. No depth evidence. |
| [Kalshi Sell Longshot 10 Last Hour](kalshi_sell_longshot_10_last_hour) | history | Indicative prices only. No depth evidence. |
| [Kalshi Sell Longshot 5 All](kalshi_sell_longshot_5_all) | history | Indicative prices only. No depth evidence. |
| [Kalshi Sell Longshot 5 Earlier](kalshi_sell_longshot_5_earlier) | history | Indicative prices only. No depth evidence. |
| [Kalshi Sell Longshot 5 Last Hour](kalshi_sell_longshot_5_last_hour) | history | Indicative prices only. No depth evidence. |
| [Last Hour](last_hour) | paper | Closed trades did not cover costs on holdout. |
| [Lead K Make](lead_k_make) | paper | Closed trades did not cover costs on holdout. |
| [Lead K Take](lead_k_take) | paper | Closed trades did not cover costs on holdout. |
| [Lead P Make](lead_p_make) | paper | No qualifying holdout fill. |
| [Lead P Take](lead_p_take) | paper | Closed trades did not cover costs on holdout. |
| [Logic Player](logic_player) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Logic Price](logic_price) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Logic Sides Above](logic_sides_above) | conditional | Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit. |
| [Logic Sides Below](logic_sides_below) | conditional | Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit. |
| [Logic Soccer Above](logic_soccer_above) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Logic Soccer Below](logic_soccer_below) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Logic Spread](logic_spread) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Logic Total](logic_total) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Logic Weather Above](logic_weather_above) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Logic Weather Below](logic_weather_below) | conditional | Conditional on all legs filling and common settlement. No qualifying holdout fill. |
| [Lottery](lottery) | paper | Closed trades did not cover costs on holdout. |
| [Make Before Last Hour](make_before_last_hour) | paper | Closed trades did not cover costs on holdout. |
| [Make Book](make_book) | paper | Closed trades did not cover costs on holdout. |
| [Make Flow Fade](make_flow_fade) | paper | Closed trades did not cover costs on holdout. |
| [Make Inflation](make_inflation) | paper | No qualifying holdout fill. |
| [Make Ingame](make_ingame) | reconstructed | Diagnostic with assumed timestamps. Closed trades did not cover costs on holdout. |
| [Make Jump Fade](make_jump_fade) | paper | Closed trades did not cover costs on holdout. |
| [Make Last Hour](make_last_hour) | paper | Closed trades did not cover costs on holdout. |
| [Make Oil](make_oil) | paper | No qualifying holdout fill. |
| [Make Rates](make_rates) | paper | No qualifying holdout fill. |
| [Make Sports](make_sports) | paper | No closed holdout trade. All filled exposure remains open. |
| [Make Weather](make_weather) | paper | Closed trades did not cover costs on holdout. |
| [Make Wide](make_wide) | paper | Closed trades did not cover costs on holdout. |
| [Make Yield](make_yield) | paper | No qualifying holdout fill. |
| [Poly Book](poly_book) | paper | Closed trades did not cover costs on holdout. |
| [Poly Favorite](poly_favorite) | paper | Open exposure could erase the closed profit. |
| [Poly Jump Fade](poly_jump_fade) | paper | Closed trades did not cover costs on holdout. |
| [Polymarket Buy Favorite 90 All](polymarket_buy_favorite_90_all) | history | No historical paired quotes available. |
| [Polymarket Buy Favorite 90 Earlier](polymarket_buy_favorite_90_earlier) | history | No historical paired quotes available. |
| [Polymarket Buy Favorite 90 Last Hour](polymarket_buy_favorite_90_last_hour) | history | No historical paired quotes available. |
| [Polymarket Buy Favorite 95 All](polymarket_buy_favorite_95_all) | history | No historical paired quotes available. |
| [Polymarket Buy Favorite 95 Earlier](polymarket_buy_favorite_95_earlier) | history | No historical paired quotes available. |
| [Polymarket Buy Favorite 95 Last Hour](polymarket_buy_favorite_95_last_hour) | history | No historical paired quotes available. |
| [Polymarket Fade Favorite 90 All](polymarket_fade_favorite_90_all) | history | No historical paired quotes available. |
| [Polymarket Fade Favorite 90 Earlier](polymarket_fade_favorite_90_earlier) | history | No historical paired quotes available. |
| [Polymarket Fade Favorite 90 Last Hour](polymarket_fade_favorite_90_last_hour) | history | No historical paired quotes available. |
| [Polymarket Fade Favorite 95 All](polymarket_fade_favorite_95_all) | history | No historical paired quotes available. |
| [Polymarket Fade Favorite 95 Earlier](polymarket_fade_favorite_95_earlier) | history | No historical paired quotes available. |
| [Polymarket Fade Favorite 95 Last Hour](polymarket_fade_favorite_95_last_hour) | history | No historical paired quotes available. |
| [Polymarket Sell Longshot 10 All](polymarket_sell_longshot_10_all) | history | No historical paired quotes available. |
| [Polymarket Sell Longshot 10 Earlier](polymarket_sell_longshot_10_earlier) | history | No historical paired quotes available. |
| [Polymarket Sell Longshot 10 Last Hour](polymarket_sell_longshot_10_last_hour) | history | No historical paired quotes available. |
| [Polymarket Sell Longshot 5 All](polymarket_sell_longshot_5_all) | history | No historical paired quotes available. |
| [Polymarket Sell Longshot 5 Earlier](polymarket_sell_longshot_5_earlier) | history | No historical paired quotes available. |
| [Polymarket Sell Longshot 5 Last Hour](polymarket_sell_longshot_5_last_hour) | history | No historical paired quotes available. |
| [Queue Drop](queue_drop) | paper | Closed trades did not cover costs on holdout. |
| [Short Longshot](short_longshot) | paper | Closed trades did not cover costs on holdout. |
| [Spread Shock Fade](spread_shock_fade) | paper | Closed trades did not cover costs on holdout. |
| [Take Inflation](take_inflation) | paper | Closed trades did not cover costs on holdout. |
| [Take Ingame](take_ingame) | reconstructed | Diagnostic with assumed timestamps. Closed trades did not cover costs on holdout. |
| [Take Oil](take_oil) | paper | No qualifying holdout fill. |
| [Take Rates](take_rates) | paper | No qualifying holdout fill. |
| [Take Sports](take_sports) | paper | Closed trades did not cover costs on holdout. |
| [Take Weather](take_weather) | paper | Closed trades did not cover costs on holdout. |
| [Take Yield](take_yield) | paper | No qualifying holdout fill. |
| [Thin Jump Fade](thin_jump_fade) | paper | Closed trades did not cover costs on holdout. |
