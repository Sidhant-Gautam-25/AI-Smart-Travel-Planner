% ============================================================================
% AI Smart Travel Planner - Optional Prolog Knowledge Base & Travel Rules
% ============================================================================
% Facts: destination(Name, Region, BudgetTier, Climate, BestSeason).
destination(jaipur, rajasthan, budget_friendly, warm, oct_to_mar).
destination(udaipur, rajasthan, moderate, pleasant, sep_to_mar).
destination(goa, konkan, moderate, tropical, nov_to_feb).
destination(manali, himachal, budget_friendly, cold, mar_to_jun).
destination(rishikesh, uttarakhand, budget_friendly, pleasant, feb_to_may).
destination(munnar, kerala, moderate, cool, sep_to_mar).
destination(varanasi, uttar_pradesh, budget_friendly, warm, oct_to_mar).
destination(andaman, islands, premium, tropical, nov_to_apr).

% Facts: interest(Destination, Category).
interest(jaipur, heritage).
interest(jaipur, culture).
interest(jaipur, shopping).
interest(jaipur, food).
interest(udaipur, heritage).
interest(udaipur, nature).
interest(udaipur, relaxation).
interest(goa, beaches).
interest(goa, nightlife).
interest(goa, adventure).
interest(manali, mountains).
interest(manali, adventure).
interest(manali, nature).
interest(rishikesh, adventure).
interest(rishikesh, wellness).
interest(rishikesh, nature).
interest(munnar, nature).
interest(munnar, mountains).
interest(munnar, relaxation).
interest(varanasi, culture).
interest(varanasi, heritage).
interest(varanasi, food).
interest(andaman, beaches).
interest(andaman, adventure).
interest(andaman, relaxation).

% Rule: budget_tier_for(DailyBudgetPerPerson, Tier).
budget_tier_for(DailyBudget, budget_friendly) :- DailyBudget < 3500.
budget_tier_for(DailyBudget, moderate) :- DailyBudget >= 3500, DailyBudget < 8000.
budget_tier_for(DailyBudget, premium) :- DailyBudget >= 8000.

% Rule: suitable_destination(Dest, Interest, DailyBudget).
suitable_destination(Dest, Interest, DailyBudget) :-
    interest(Dest, Interest),
    destination(Dest, _, Tier, _, _),
    compatible_tier(DailyBudget, Tier).

compatible_tier(DailyBudget, budget_friendly) :- DailyBudget >= 1500.
compatible_tier(DailyBudget, moderate) :- DailyBudget >= 3000.
compatible_tier(DailyBudget, premium) :- DailyBudget >= 6500.

% Rule: trip_pace(Days, Pace).
trip_pace(Days, quick_getaway) :- Days =< 3.
trip_pace(Days, balanced_explorer) :- Days >= 4, Days =< 6.
trip_pace(Days, immersive_journey) :- Days >= 7.
