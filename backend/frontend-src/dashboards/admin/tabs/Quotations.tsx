import type { JSX } from "preact";
import type { TabProps } from "../AdminApp";
import { Archive } from "./quotations/Archive";
import { Editor } from "./quotations/Editor";
import { View } from "./quotations/View";

export default function Quotations({ route }: TabProps): JSX.Element {
  const [, id, action] = route.path;
  if (!id) return <Archive route={route} />;
  if (id === "new") return <Editor key="new" id={null} requestId={route.query.get("request")} />;
  if (action === "edit") return <Editor key={id} id={id} requestId={null} />;
  return <View key={id} id={id} />;
}
