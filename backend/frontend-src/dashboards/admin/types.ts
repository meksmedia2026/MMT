export interface Brand {
  logo: string;
  logoOnDark: string;
  icon: string;
  wide: boolean;
  temporary: boolean;
  name: string;
}

export interface Bootstrap {
  brand: Brand;
  admin: { id: string; name: string; email: string; role: "owner" | "editor" };
  csrf: string;
  siteUrl: string;
  features: { uploads: boolean; email: boolean; wording: boolean; indexing: boolean };
}

export interface Service {
  id: string;
  slug: string;
  title: string;
  category: string;
  icon: string;
  summary: string;
  description: string;
  features: string[];
  cover_url: string;
  cover_alt: string;
  published: boolean;
  seo_title: string;
  seo_description: string;
  keywords: string[];
}

export interface Faq {
  id: string;
  question: string;
  answer: string;
  service_id: string;
  published: boolean;
}

export interface TeamMember {
  id: string;
  name: string;
  position: string;
  desc: string;
  photo: string;
  published: boolean;
}

export interface MediaItem {
  id: string;
  slug: string;
  type: "image" | "video";
  url: string;
  thumbnail: string;
  title: string;
  description: string;
  alt: string;
  location: string;
  service_id: string;
  published: boolean;
  created_at: string;
}

export interface Testimonial {
  id: string;
  name: string;
  state: string;
  rating: number;
  text: string;
  media_url: string;
  media_type: "" | "image" | "video";
  media_thumbnail: string;
  approved: boolean;
  created_at: string;
}

export interface Paged<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}

export type MessageStatus = "new" | "read" | "replied";
export interface Message {
  id: string;
  name: string;
  contact: string;
  state: string;
  message: string;
  status: MessageStatus;
  note: string;
  created_at: string;
}

export type RequestStatus = "new" | "contacted" | "quoted" | "closed";
export interface QuoteRequest {
  id: string;
  fullname: string;
  contact: string;
  state: string;
  service: string;
  extras: string[];
  date: string;
  details: string;
  status: RequestStatus;
  note: string;
  quotation_id: string | null;
  quotation_number: string | null;
  created_at: string;
}

export interface Material {
  id: string;
  name: string;
  category: string;
  unit: string;
  price: string;
  description: string;
}

export type DocumentType = "quotation" | "bill_of_quantities" | "proforma_invoice";
export type QuotationStatus = "draft" | "sent" | "accepted" | "declined";
export type DiscountType = "none" | "percent" | "amount";

export interface QuotationItem {
  name: string;
  category: string;
  description: string;
  unit: string;
  quantity: string;
  unit_price: string;
  amount: string;
}

export interface Quotation {
  id: string;
  number: string;
  document_type: DocumentType;
  status: QuotationStatus;
  client_name: string;
  client_company: string;
  client_email: string;
  client_phone: string;
  client_address: string;
  project_title: string;
  project_location: string;
  issue_date: string;
  valid_until: string | null;
  sections: { title: string; items: QuotationItem[]; subtotal: string }[];
  discount_type: DiscountType;
  discount_value: string;
  vat_enabled: boolean;
  vat_rate: string;
  introduction: string;
  scope: string;
  timeline: string;
  payment_terms: string;
  warranty: string;
  notes: string;
  show_bank_details: boolean;
  quote_request_id: string;
  totals: { subtotal: string; discount: string; taxable: string; vat: string; total: string };
  revision: number;
  history: { at: string; action: string; by: string; detail: string }[];
  share_expires_at: string | null;
  deleted_at: string | null;
  updated_at: string;
}

export interface SearchMatch {
  label: string;
  before: string;
  match: string;
  after: string;
}

export interface QuotationSummary
  extends Pick<
    Quotation,
    "id" | "number" | "document_type" | "status" | "client_name" | "client_company" | "project_title" | "issue_date" | "totals" | "deleted_at"
  > {
  item_count: number;
  matches: SearchMatch[];
}

export interface Archive {
  years: { year: number; count: number; total: string; months: { month: number; count: number; total: string }[] }[];
  deleted: number;
}

export interface PageField {
  key: string;
  label: string;
  type: "text" | "textarea" | "image" | "list";
  group: string;
  hint?: string;
  columns?: { key: string; label: string }[];
}
export type PageValue = string | Record<string, string>[];
export interface PageContent {
  key: string;
  name: string;
  path: string;
  fields: PageField[];
  values: Record<string, PageValue>;
  updated_at: string | null;
}

export interface Company {
  name: string;
  short_name: string;
  tagline: string;
  description: string;
  alternate_names: string[];
  phone: string;
  phone_alt: string;
  whatsapp: string;
  email: string;
  street: string;
  city: string;
  state: string;
  postal_code: string;
  latitude: string;
  longitude: string;
  hours: string;
  registration_number: string;
  founded_year: string;
  service_areas: string[];
  instagram: string;
  facebook: string;
  x: string;
  youtube: string;
  tiktok: string;
  linkedin: string;
  google_business: string;
  logo_url: string;
  icon_url: string;
  share_image_url: string;
}

export interface SeoSettings {
  google_verification: string;
  bing_verification: string;
  yandex_verification: string;
  keywords: string[];
  allow_ai_crawlers: boolean;
}

export interface NotificationSettings {
  recipient: string;
  notify_messages: boolean;
  notify_quote_requests: boolean;
  notify_testimonials: boolean;
}

export interface QuotationSettings {
  prefix: string;
  vat_enabled: boolean;
  vat_rate: string;
  validity_days: number;
  payment_terms: string;
  warranty: string;
  notes: string;
  bank_name: string;
  account_name: string;
  account_number: string;
  signatory_name: string;
  signatory_title: string;
  tax_id: string;
}

export interface Settings {
  company: Company;
  seo: SeoSettings;
  notifications: NotificationSettings;
  quotation: QuotationSettings;
  states: string[];
}

export interface SeoReport {
  base_url: string;
  sitemap: string;
  pages: number;
  rows: { name: string; path: string; tab: string; issues: string[] }[];
  submissions: { id: string; created_at: string; count: number; ok: boolean; detail: string }[];
}

export interface Overview {
  visits: { series: { day: string; views: number }[]; total: number; previous_total: number; pages: { path: string; views: number }[] };
  waiting: { messages: number; quote_requests: number; testimonials: number };
  content: { services: number; photos: number; videos: number };
  quotations: { count: number; total: string; accepted: string };
  recent_requests: QuoteRequest[];
  recent_quotations: QuotationSummary[];
  setup: { logo: boolean; address: boolean; email: boolean; hours: boolean; photos: boolean; team: boolean };
}

export interface AdminUser {
  id: string;
  name: string;
  email: string;
  role: "owner" | "editor";
  last_login_at: string | null;
}
