import Header from "@/components/Header";
import Footer from "@/components/Footer";
import Contact from "@/components/Contact";
import MinimalHome from "@/components/concept3/MinimalHome";
import VideoSection from "@/components/VideoSection";
import { getSiteData, getVideos, videosFor, type Locale } from "@/lib/api";

export default async function Home({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const [data, videos] = await Promise.all([getSiteData(), getVideos()]);

  return (
    <>
      <Header settings={data.settings} departments={data.departments} />
      <MinimalHome
        settings={data.settings}
        departments={data.departments}
        credentials={data.credentials}
        gallery={data.gallery}
        stats={data.stats}
        partners={data.partners}
        properties={data.properties}
        realisations={data.realisations}
        locale={locale as Locale}
      />
      <VideoSection videos={videosFor(videos, "home")} locale={locale as Locale} kind="home" className="bg-bg-alt" />
      <Contact settings={data.settings} />
      <Footer settings={data.settings} departments={data.departments} locale={locale as Locale} />
    </>
  );
}
