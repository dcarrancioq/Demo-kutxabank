// Product Deployment (BIAN): estado de comercialización derivado de las fechas de vigencia del producto.
export type DeploymentStatus = 'SCHEDULED' | 'ACTIVE' | 'CLOSED';

export const deploymentStatus = (
  startDate?: string | null,
  closeDate?: string | null,
  today = new Date(),
): DeploymentStatus => {
  const t = today.toISOString().slice(0, 10);
  if (closeDate && closeDate < t) return 'CLOSED';
  if (startDate && startDate > t) return 'SCHEDULED';
  return 'ACTIVE';
};

export const DEPLOYMENT_LABEL: Record<DeploymentStatus, string> = {
  SCHEDULED: 'Programado',
  ACTIVE: 'En comercialización',
  CLOSED: 'Cerrado',
};
