import type { JSX } from "preact";
import { boot, useResource } from "../api";
import { Icon, Loader, LoadError, PageTitle, Pill } from "../components/ui";
import { STATUSES, count, day } from "../format";
import { shortNaira } from "../money";
import type { Overview as Data } from "../types";

const SETUP: [keyof Data["setup"], string, string][] = [
  ["logo", "Replace the temporary logo", "settings"],
  ["address", "Add your office address", "settings"],
  ["email", "Add your public email address", "settings"],
  ["hours", "Add your opening hours", "settings"],
  ["photos", "Upload photos from real jobs", "gallery"],
  ["team", "Introduce your team", "team"],
];

export default function Overview(): JSX.Element {
  const { data, error, reload } = useResource<Data>("/overview");
  if (error) return <LoadError message={error} retry={reload} />;
  if (!data) return <Loader />;
  const { visits, waiting, quotations, content } = data;
  const missing = SETUP.filter(([key]) => !data.setup[key]);
  const change = visits.previous_total ? Math.round(((visits.total - visits.previous_total) / visits.previous_total) * 100) : null;
  return (
    <>
      <PageTitle title={`Welcome, ${boot.admin.name}`}><a class="btn primary" href="#/quotations/new"><Icon name="plus" />New quotation</a></PageTitle>
      <section class="waiting" aria-label="Waiting for you">
        <a href="#/requests?status=new"><strong>{waiting.quote_requests}</strong><span>{waiting.quote_requests === 1 ? "new quote request" : "new quote requests"}</span></a>
        <a href="#/messages?status=new"><strong>{waiting.messages}</strong><span>{waiting.messages === 1 ? "unread message" : "unread messages"}</span></a>
        <a href="#/reviews"><strong>{waiting.testimonials}</strong><span>{waiting.testimonials === 1 ? "testimonial to approve" : "testimonials to approve"}</span></a>
      </section>
      <div class="columns">
        <section class="panel">
          <header class="panel-head"><h2>Page views, last 30 days</h2></header>
          <p class="figure">{visits.total.toLocaleString("en-NG")} {change !== null && <small>{change >= 0 ? `up ${change}%` : `down ${-change}%`} on the 30 days before</small>}</p>
          <Chart series={visits.series} />
          {visits.pages.length > 0 && <table class="plain"><tbody>{visits.pages.map((p) => <tr key={p.path}><td>{p.path}</td><td class="num">{p.views.toLocaleString("en-NG")}</td></tr>)}</tbody></table>}
        </section>
        <div class="stack">
          <section class="panel">
            <header class="panel-head"><h2>Quotations this month</h2><a href="#/quotations">Open the archive</a></header>
            <p class="figure">{shortNaira(quotations.total)}<small>{count(quotations.count, "document")}, {shortNaira(quotations.accepted)} accepted</small></p>
            <ul class="mini">{data.recent_quotations.map((q) => (
              <li key={q.id}><a href={`#/quotations/${q.id}`}><span><strong>{q.client_company || q.client_name}</strong><small>{q.number}, {day(q.issue_date)}</small></span><span class="end">{shortNaira(q.totals.total)}<Pill tone={q.status}>{STATUSES[q.status]}</Pill></span></a></li>
            ))}</ul>
          </section>
          {missing.length > 0 && (
            <section class="panel">
              <header class="panel-head"><h2>Finish setting up</h2></header>
              <ul class="mini">{missing.map(([key, text, tab]) => <li key={key}><a href={`#/${tab}`}><span>{text}</span><Icon name="arrow-right" /></a></li>)}</ul>
            </section>
          )}
        </div>
      </div>
      <section class="panel">
        <header class="panel-head"><h2>Latest quote requests</h2><a href="#/requests">See all</a></header>
        {data.recent_requests.length ? (
          <ul class="mini">{data.recent_requests.map((r) => <li key={r.id}><a href="#/requests"><span><strong>{r.fullname}</strong><small>{r.service}, {r.state}</small></span><span class="end">{day(r.created_at)}</span></a></li>)}</ul>
        ) : <p class="muted">Requests sent from the website will appear here.</p>}
      </section>
      <p class="muted">Live on the website: {count(content.services, "service")}, {count(content.photos, "photo")} and {count(content.videos, "video")}.</p>
    </>
  );
}

function Chart({ series }: { series: { day: string; views: number }[] }): JSX.Element {
  const top = Math.max(4, ...series.map((s) => s.views));
  return (
    <figure class="chart">
      <div class="bars" role="img" aria-label={`Views per day from ${day(series[0]!.day)} to ${day(series.at(-1)!.day)}. The busiest day had ${top} views.`}>
        {series.map((s) => <span key={s.day} title={`${day(s.day)}: ${count(s.views, "view")}`} style={{ height: `${Math.max(1.5, (s.views / top) * 100)}%` }} class={s.views ? "" : "none"} />)}
      </div>
      <figcaption><span>{day(series[0]!.day)}</span><span>{day(series.at(-1)!.day)}</span></figcaption>
    </figure>
  );
}
