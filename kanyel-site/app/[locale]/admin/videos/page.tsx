import ResourceCrud from "@/components/admin/ResourceCrud";
import { VIDEOS_RESOURCE } from "@/lib/adminResources";

export default function AdminVideosPage() {
  return <ResourceCrud resource={VIDEOS_RESOURCE} />;
}
