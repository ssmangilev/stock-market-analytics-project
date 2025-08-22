import pandas as pd
import numpy as np


def get_predictions_correctness(df:pd.DataFrame, new_df: pd.DataFrame, to_predict:str):
    PREDICTIONS = [k for k in df.keys() if k.startswith('pred')]
    print(f'Prediction columns founded: {PREDICTIONS}')

    # add columns is_correct_
    for pred in PREDICTIONS:
        part1 = pred.split('_')[0] # first prefix before '_'
        df[f'is_correct_{part1}'] =  (new_df[pred] == new_df[to_predict]).astype(int)

    # IS_CORRECT features set
    IS_CORRECT =  [k for k in df.keys() if k.startswith('is_correct_')]
    print(f'Created columns is_correct: {IS_CORRECT}')

    print('Precision on TEST set for each prediction:')
    # define "Precision" for ALL predictions on a Test dataset (~4 last years of trading)
    for i,column in enumerate(IS_CORRECT):
        prediction_column = PREDICTIONS[i]
        is_correct_column = column
        filter = (new_df.split=='test') & (new_df[prediction_column]==1)
        print(f'Prediction column:{prediction_column} , is_correct_column: {is_correct_column}')
        print(new_df[filter][is_correct_column].value_counts())
        print(new_df[filter][is_correct_column].value_counts()/len(new_df[filter]))
        print('---------')

    return PREDICTIONS, IS_CORRECT


def main(new_df: pd.DataFrame, model, X_all):
    new_df['pred0_manual_cci'] = (new_df.cci>200).astype(int)
    new_df['pred1_manual_prev_g1'] = (new_df.growth_30d>1).astype(int)
    new_df['pred2_manual_prev_g1_and_snp'] = ((new_df['growth_30d'] > 1) & (new_df['growth_snp500_30d'] > 1)).astype(int)


    PREDICTIONS = [k for k in new_df.keys() if k.startswith('pred')]
    PREDICTIONS, IS_CORRECT = get_predictions_correctness(new_df, new_df, to_predict='is_positive_growth_30d_future')
    # make predictions of probabilities using the Random Forest model (rf_best)

    y_pred_all = model.predict_proba(X_all)
    y_pred_all_class1 = [k[1] for k in y_pred_all] #list of predictions for class "1"
    y_pred_all_class1_array = np.array(y_pred_all_class1) # (Numpy Array) np.array of predictions for class "1" , converted from a list
    # defining a new prediction vector is easy now, as the dimensions will match
    new_df['proba_pred10'] = y_pred_all_class1_array
    new_df['pred10_rf_best_rule_55'] = (y_pred_all_class1_array >= 0.55).astype(int)

    new_df['proba_pred11'] = y_pred_all_class1_array
    new_df['pred11_rf_best_rule_65'] = (y_pred_all_class1_array >= 0.65).astype(int)
    # Pred 10: How many positive prediction per day (out of 33 stocks possible)
    # Unique trading days on Test (4 years)
    new_df[(new_df.split=='test')].Date.nunique()

    sim1_results = [] # results in Array

# Iterate over all predictions
    for pred in PREDICTIONS:
        print(f'Calculating sumulation for prediction {pred}:')
        print(f"    Count times of investment {len(new_df[(new_df.split=='test')&(new_df[pred]==1)])} out of {len(new_df[(new_df.split=='test')])} TEST records")

        # Prefix: e.g. pred1 or pred10
        pred_prefix= pred.split('_')[0]

        # Fin. result columns: define new records for EACH positive prediction
        new_df['sim1_gross_rev_'+pred_prefix] = new_df[pred] * 100 * (new_df['growth_future_30d']-1)
        new_df['sim1_fees_'+pred_prefix] = -new_df[pred] * 100 * 0.002
        new_df['sim1_net_rev_'+pred_prefix] = new_df['sim1_gross_rev_'+pred_prefix] + new_df['sim1_fees_'+pred_prefix]

        # calculate agg. results for each PREDICTION columns (pred) on TEST
        filter_test_and_positive_pred = (new_df.split=='test')&(new_df[pred]==1) # filter records on TEST set, when current prediction is 1 (we invest $100 for 1 week ahead - 5 periods)
        sim1_count_investments = len(new_df[filter_test_and_positive_pred])
        sim1_gross_rev = new_df[filter_test_and_positive_pred]['sim1_gross_rev_'+pred_prefix].sum()
        sim1_fees = new_df[filter_test_and_positive_pred]['sim1_fees_'+pred_prefix].sum()
        sim1_net_rev = new_df[filter_test_and_positive_pred]['sim1_net_rev_'+pred_prefix].sum()

        if sim1_gross_rev>0:
            sim1_fees_percentage = -sim1_fees/sim1_gross_rev
        else:
            sim1_fees_percentage = None

        if sim1_count_investments>0:
            sim1_average_net_revenue = sim1_net_rev/sim1_count_investments
        else:
            sim1_average_net_revenue = None

        # APPROXIMATE CAPITAL REQUIRED and CAGR Calculation
        df_investments_count_daily = pd.DataFrame(new_df[filter_test_and_positive_pred].groupby('Date')[pred].count())
        sim1_avg_investments_per_day = df_investments_count_daily[pred].mean()
        sim1_q75_investments_per_day = df_investments_count_daily[pred].quantile(0.75)  # 75% case - how many $100 investments per day do we have?
        # df_investments_count_daily[pred].mean()
        sim1_capital = 100 * 30 * sim1_q75_investments_per_day # 30 (trading) days  in a row with positive predictions
        # CAGR: average growth per year. E.g. if you have 1.5 return (50% growth in 4 years) --> (1.5)**(1/4) = 1.106 or 10.6% average
        sim1_CAGR = ((sim1_capital+sim1_net_rev)/sim1_capital)**(1/4)

        # append to DF
        sim1_results.append((pred,sim1_count_investments,sim1_gross_rev,sim1_fees,sim1_net_rev,sim1_fees_percentage,sim1_average_net_revenue,sim1_avg_investments_per_day,sim1_capital,sim1_CAGR))


        # output for all predictions with some positive predictions
        if  sim1_count_investments>1:
            print(f"    Financial Result: \n {new_df[filter_test_and_positive_pred][['sim1_gross_rev_'+pred_prefix,'sim1_fees_'+pred_prefix,'sim1_net_rev_'+pred_prefix]].sum()}")
            print(f"        Count Investments in 4 years (on TEST): {sim1_count_investments}")
            print(f"        Gross Revenue: ${int(sim1_gross_rev)}")
            print(f"        Fees (0.2% for buy+sell): ${int(-sim1_fees)}")
            print(f"        Net Revenue: ${int(sim1_net_rev)}")
            print(f"        Fees are {int(-100.0*sim1_fees/sim1_gross_rev)} % from Gross Revenue")
            print(f"        Capital Required : ${int(sim1_capital)} (Vbegin)")
            print(f"        Final value (Vbegin + Net_revenue) : ${int(sim1_capital + sim1_net_rev)} (Vfinal)")

            print(f"        Average CAGR on TEST (4 years) : {np.round(sim1_CAGR,3)}, or {np.round(100.0*(sim1_CAGR-1),1)}% ")

            print(f"        Average daily stats: ")
            print(f"            Average net revenue per investment: ${np.round(sim1_net_rev/sim1_count_investments,2)} ")
            print(f"            Average investments per day: {int(np.round(sim1_avg_investments_per_day))} ")
            print(f"            Q75 investments per day: {int(np.round(sim1_q75_investments_per_day))} ")
            print('=============================================+')


    # results in a DataFrame from an Array
    columns_simulation = ['prediction', 'sim1_count_investments', 'sim1_gross_rev', 'sim1_fees', 'sim1_net_rev', 'sim1_fees_percentage','sim1_average_net_revenue','sim1_avg_investments_per_day','sim1_capital','sim1_CAGR']

    df_sim1_results = pd.DataFrame(sim1_results,columns=columns_simulation)
    df_sim1_results['sim1_growth_capital_4y'] = (df_sim1_results.sim1_net_rev+df_sim1_results.sim1_capital) / df_sim1_results.sim1_capital
    return df_sim1_results
