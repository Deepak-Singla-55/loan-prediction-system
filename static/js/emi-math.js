"use strict";
function calculateEMI(amount, annualRate, months) {
  if (!Number.isFinite(amount) || amount < .01 || amount > 9999999999.99 ||
      !Number.isFinite(annualRate) || annualRate < 0 || annualRate > 100 ||
      !Number.isInteger(months) || months < 1 || months > 600) {
    throw new RangeError("Enter a valid amount, interest rate, and tenure.");
  }
  const principal = Math.round(amount * 100);
  const rate = annualRate / 1200;
  const exactPayment = rate === 0 ? principal / months : principal * (rate / -Math.expm1(-months * Math.log1p(rate)));
  const payment = Math.round(exactPayment);
  let balance = principal;
  let totalInterest = 0;
  const rows = [];
  for (let month = 1; month <= months; month++) {
    const interest = Math.round(balance * rate);
    const repaid = month === months ? balance : Math.min(balance, Math.max(0, payment - interest));
    balance -= repaid;
    totalInterest += interest;
    rows.push([month, repaid + interest, repaid, interest, balance]);
  }
  return {payment, principal, interest: totalInterest, total: principal + totalInterest, rows};
}

if (typeof module !== "undefined" && module.exports) module.exports = calculateEMI;
