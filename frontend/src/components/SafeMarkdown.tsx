import { Component, type ReactNode } from "react";
import Markdown from "./Markdown";

class Boundary extends Component<{ source: string; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (this.state.failed) {
      return (
        <pre className="my-2 whitespace-pre-wrap break-words text-[15px] leading-7 text-neutral-200">
          {this.props.source}
        </pre>
      );
    }
    return this.props.children;
  }
}

export default function SafeMarkdown({ source }: { source: string }) {
  return (
    <Boundary source={source}>
      <Markdown source={source} />
    </Boundary>
  );
}
