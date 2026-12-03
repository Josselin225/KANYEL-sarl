import ResourceCrud from "@/components/admin/ResourceCrud";
import { DEPARTMENT_VIDEOS_RESOURCE } from "@/lib/adminResources";

export default function AdminDepartmentVideosPage() {
  return <ResourceCrud resource={DEPARTMENT_VIDEOS_RESOURCE} />;
}
