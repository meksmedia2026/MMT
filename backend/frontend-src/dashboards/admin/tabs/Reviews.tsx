import type { JSX } from "preact";
import { useState } from "preact/hooks";
import { api, useResource } from "../api";
import { useFeedback } from "../components/feedback";
import { EmptyState, Icon, Loader, LoadError, PageTitle, Pill } from "../components/ui";
import { day, thumb } from "../format";
import type { Testimonial } from "../types";

export default function Reviews(): JSX.Element {
  const { data, error, reload } = useResource<Testimonial[]>("/testimonials");
  const [show, setShow] = useState("");
  const { ask, fail, notify } = useFeedback();
  const approve = async (review: Testimonial, approved: boolean): Promise<void> => {
    try {
      await api(`/testimonials/${review.id}`, { method: "PATCH", body: { approved } });
      notify(approved ? "Now on the website" : "Taken off the website");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  const remove = async (review: Testimonial): Promise<void> => {
    if (!(await ask({ title: `Delete the review from ${review.name}?`, text: "It will be gone for good, with any photo or video attached.", action: "Delete", danger: true }))) return;
    try {
      await api(`/testimonials/${review.id}`, { method: "DELETE" });
      notify("Review deleted");
      reload();
    } catch (reason) {
      fail(reason);
    }
  };
  const items = data?.filter((r) => !show || r.approved === (show === "live"));
  return (
    <>
      <PageTitle title="Testimonials"><select class="filter" aria-label="Show" value={show} onChange={(e) => setShow(e.currentTarget.value)}><option value="">All</option><option value="waiting">Waiting for approval</option><option value="live">On the website</option></select></PageTitle>
      {error ? <LoadError message={error} retry={reload} /> : !items ? <Loader /> : !items.length ? (
        <EmptyState title={show ? "Nothing here" : "No testimonials yet"}><p>Send customers to <a href="/submit-testimonials" target="_blank" rel="noopener">your review page</a>. Nothing is published until you approve it.</p></EmptyState>
      ) : (
        <ul class="reviews">{items.map((r) => (
          <li key={r.id} class="panel">
            <header><span><strong>{r.name}</strong><small>{r.state}, {day(r.created_at)}</small></span><Pill tone={r.approved ? "accepted" : "new"}>{r.approved ? "On the website" : "Waiting"}</Pill></header>
            <p class="stars" aria-label={`${r.rating} out of 5`}>{"★".repeat(r.rating)}<span>{"★".repeat(5 - r.rating)}</span></p>
            <p>{r.text}</p>
            {r.media_type === "image" && <a href={r.media_url} target="_blank" rel="noopener"><img src={thumb(r.media_url)} alt={`Sent by ${r.name}`} loading="lazy" /></a>}
            {r.media_type === "video" && <video src={r.media_url} poster={r.media_thumbnail} controls preload="none" />}
            <div class="row"><button type="button" class={`btn small${r.approved ? "" : " primary"}`} onClick={() => void approve(r, !r.approved)}>{r.approved ? "Take off the website" : "Approve"}</button><button type="button" class="btn small danger-text" onClick={() => void remove(r)}><Icon name="trash-2" />Delete</button></div>
          </li>
        ))}</ul>
      )}
    </>
  );
}
