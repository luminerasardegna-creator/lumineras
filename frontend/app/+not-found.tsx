import React from "react";
import NotHere from "@/src/components/NotHere";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

export default function NotFound() {
  const { lang } = useAuth();
  return <NotHere title={t(lang, "nf_page")} text={t(lang, "nf_page_sub")} />;
}
