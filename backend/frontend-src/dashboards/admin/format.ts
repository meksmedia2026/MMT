import type { DocumentType, QuotationStatus } from "./types";

export const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
export const DOCUMENTS: Record<DocumentType, string> = {
  quotation: "Quotation",
  bill_of_quantities: "Bill of Quantities",
  proforma_invoice: "Proforma Invoice",
};
export const STATUSES: Record<QuotationStatus, string> = { draft: "Draft", sent: "Sent", accepted: "Accepted", declined: "Declined" };

const dateFormat = new Intl.DateTimeFormat("en-NG", { day: "numeric", month: "short", year: "numeric" });
const timeFormat = new Intl.DateTimeFormat("en-NG", { day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit" });

export const day = (value: string): string => dateFormat.format(new Date(value.length === 10 ? `${value}T12:00:00` : value));
export const moment = (value: string): string => timeFormat.format(new Date(value));
export const count = (n: number, one: string, many = `${one}s`): string => `${n.toLocaleString("en-NG")} ${n === 1 ? one : many}`;

export function isoDate(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}
export function addDays(iso: string, days: number): string {
  const date = new Date(`${iso}T12:00:00`);
  date.setDate(date.getDate() + days);
  return isoDate(date);
}

/** Turns 0703 816 4548 into 2347038164548 for WhatsApp and phone links. */
export function international(phone: string): string {
  const digits = phone.replace(/\D/g, "");
  return digits.startsWith("0") ? `234${digits.slice(1)}` : digits;
}
export const contactLink = (contact: string): string => (contact.includes("@") ? `mailto:${contact}` : `tel:+${international(contact)}`);

export function thumb(url: string, width = 480): string {
  if (url.includes("/image/upload/")) return url.replace("/image/upload/", `/image/upload/f_auto,q_auto,c_limit,w_${width}/`);
  return url.replace(/-\d+\.webp$/, "-480.webp");
}
