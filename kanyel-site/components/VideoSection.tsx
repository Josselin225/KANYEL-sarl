"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import type { ApiVideo, Locale } from "@/lib/api";
import { Reveal, RevealGroup, RevealItem } from "@/components/Reveal";

export type VideoSectionKind = "home" | "department" | "realisation" | "article" | "property";

function IconPlay() {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className="ml-1 h-7 w-7" aria-hidden="true">
      <path d="M8 5.5v13l10.5-6.5L8 5.5Z" />
    </svg>
  );
}

/**
 * Vidéo YouTube en « façade » : seule la miniature est affichée au départ.
 * Le lecteur YouTube (lourd, et qui dépose des cookies) n'est chargé qu'au
 * clic, en mode confidentialité renforcée (youtube-nocookie.com).
 */
function VideoCard({ video, locale }: { video: ApiVideo; locale: Locale }) {
  const t = useTranslations("videos");
  const [playing, setPlaying] = useState(false);
  const title = (locale === "en" ? video.title_en : video.title_fr) || video.title_fr || video.title_en;
  const id = video.youtube_id;
  if (!id) return null;

  return (
    <RevealItem className="overflow-hidden rounded-2xl bg-white shadow-soft">
      <div className="relative aspect-video bg-navy-deep">
        {playing ? (
          <iframe
            src={`https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0&modestbranding=1`}
            title={title || t("play")}
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
            referrerPolicy="strict-origin-when-cross-origin"
            allowFullScreen
            className="absolute inset-0 h-full w-full"
          />
        ) : (
          <button
            type="button"
            onClick={() => setPlaying(true)}
            aria-label={title ? `${t("play")} : ${title}` : t("play")}
            className="group absolute inset-0 h-full w-full"
          >
            {video.thumbnail && (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={video.thumbnail}
                alt=""
                loading="lazy"
                className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-105"
              />
            )}
            <span className="absolute inset-0 bg-navy-deep/30 transition-colors group-hover:bg-navy-deep/15" />
            <span className="absolute left-1/2 top-1/2 flex h-16 w-16 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-white/95 text-navy shadow-soft-lg transition-transform group-hover:scale-110">
              <IconPlay />
            </span>
          </button>
        )}
      </div>
      {(title || !playing) && (
        <div className="flex items-center justify-between gap-3 px-4 py-3">
          <p className="text-sm font-semibold text-navy">{title}</p>
          <a
            href={`https://www.youtube.com/watch?v=${id}`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-ink-dim hover:text-navy hover:underline"
          >
            {t("watchOnYoutube")}
            <svg viewBox="0 0 24 24" fill="none" className="h-3.5 w-3.5" aria-hidden="true">
              <path d="M7 17 17 7M9 7h8v8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </a>
        </div>
      )}
    </RevealItem>
  );
}

/**
 * Section « En vidéo » réutilisée sur l'accueil et les pages d'activité, de
 * réalisation, d'actualité et de bien. N'affiche rien s'il n'y a aucune vidéo.
 */
export default function VideoSection({
  videos,
  locale,
  kind,
  className = "bg-bg",
}: {
  videos: ApiVideo[];
  locale: Locale;
  kind: VideoSectionKind;
  className?: string;
}) {
  const t = useTranslations("videos");
  if (videos.length === 0) return null;

  return (
    <section className={`${className} py-16 sm:py-20`}>
      <div className="mx-auto max-w-6xl px-5 sm:px-8">
        <Reveal className="mx-auto max-w-xl text-center">
          <span className="inline-flex items-center gap-2 rounded-full bg-gold-soft px-4 py-1.5 text-xs font-semibold uppercase tracking-[0.25em] text-gold-dark">
            {t("kicker")}
          </span>
          <h2 className="mt-4 font-display text-2xl font-semibold text-navy sm:text-3xl">{t(`title.${kind}`)}</h2>
        </Reveal>
        <RevealGroup className={`mt-10 grid gap-6 ${videos.length > 1 ? "md:grid-cols-2" : "mx-auto max-w-3xl"}`}>
          {videos.map((video) => (
            <VideoCard key={video.id} video={video} locale={locale} />
          ))}
        </RevealGroup>
      </div>
    </section>
  );
}
