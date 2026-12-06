import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

df = pd.read_csv("dataset/loan_data.csv")

print(df.head())

df.columns = df.columns.str.strip()

print(df.columns)

print(df.isnull().sum())

print(df.duplicated().sum())

df = df.drop_duplicates()
df = df.drop(columns=["loan_id"])

df["education"] = df["education"].str.strip()

df["self_employed"] = df["self_employed"].str.strip()

df["loan_status"] = df["loan_status"].str.strip()

print(df["education"].unique())
print(df["self_employed"].unique())
print(df["loan_status"].unique())


df.to_csv("dataset/cleaned_loan_data.csv", index=False)

print("Cleaned dataset saved successfully!")

sns.countplot(data=df, x="loan_status")

plt.title("Loan Approval Status")
plt.xlabel("Loan Status")
plt.ylabel("Total Applications")

plt.show()

plt.hist(df["income_annum"], bins=20, edgecolor="black")

plt.title("Annual Income Distribution")
plt.xlabel("Annual Income")
plt.ylabel("Frequency")

plt.show()

sns.boxplot(data=df, x="loan_status", y="cibil_score")

plt.title("CIBIL Score vs Loan Approval")
plt.show()

sns.scatterplot(data=df, x="income_annum", y="loan_amount", hue="loan_status")

plt.title("Income vs Loan Amount")
plt.show()

plt.figure(figsize=(12, 8))

sns.heatmap(df.corr(numeric_only=True), annot=True, cmap="coolwarm")

plt.title("Correlation Heatmap")
plt.show()
