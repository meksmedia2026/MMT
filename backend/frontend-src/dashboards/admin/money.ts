import type { DiscountType } from "./types";

/** Exact arithmetic on whole numbers. The server repeats the same sums and its result is the one saved. */
export function scaled(value: string, places: number): bigint | null {
  const match = /^\s*(\d*)(?:\.(\d*))?\s*$/.exec(value.replace(/,/g, ""));
  if (!match || (!match[1] && !match[2])) return null;
  const fraction = match[2] ?? "";
  if (fraction.length > places) return null;
  return BigInt((match[1] || "0") + fraction.padEnd(places, "0"));
}

const divide = (value: bigint, by: bigint): bigint => (value * 2n + by) / (by * 2n);

export const lineKobo = (quantity: string, price: string): bigint =>
  divide((scaled(quantity, 3) ?? 0n) * (scaled(price, 2) ?? 0n), 1000n);

export interface Totals {
  subtotal: bigint;
  discount: bigint;
  taxable: bigint;
  vat: bigint;
  total: bigint;
}

export function totals(lines: bigint[], discountType: DiscountType, discountValue: string, vat: boolean, rate: string): Totals {
  const subtotal = lines.reduce((sum, line) => sum + line, 0n);
  const value = scaled(discountValue, 2) ?? 0n;
  const discount = discountType === "percent" ? divide(subtotal * value, 10000n) : discountType === "amount" ? value : 0n;
  const taxable = subtotal - discount;
  const tax = vat && taxable > 0n ? divide(taxable * (scaled(rate, 2) ?? 0n), 10000n) : 0n;
  return { subtotal, discount, taxable, vat: tax, total: taxable + tax };
}

export function naira(kobo: bigint): string {
  const negative = kobo < 0n;
  const digits = (negative ? -kobo : kobo).toString().padStart(3, "0");
  return `${negative ? "-" : ""}₦${digits.slice(0, -2).replace(/\B(?=(\d{3})+$)/g, ",")}.${digits.slice(-2)}`;
}

export const formatNaira = (value: string): string => naira(scaled(value, 2) ?? 0n);
export const shortNaira = (value: string): string => formatNaira(value).replace(/\.00$/, "");
