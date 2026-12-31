import React from "react";
import { splashFail } from "@/src/splash";

/** If a page breaks, the visitor gets a message with a button instead of a blank screen. */
export default class CrashGuard extends React.Component<{ children: React.ReactNode }, { broken: boolean }> {
  state = { broken: false };
  static getDerivedStateFromError() { return { broken: true }; }
  componentDidCatch(error: unknown) { console.error("LUMI", error); splashFail(); }
  render() { return this.state.broken ? null : this.props.children; }
}
