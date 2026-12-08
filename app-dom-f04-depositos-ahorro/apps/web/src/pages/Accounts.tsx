import { AccountList } from '../components/AccountList';
import { PageHeader } from '../components/ui';

export function Accounts() {
  return (
    <>
      <PageHeader
        eyebrow="Cuentas · Savings Account / Current Account"
        title="Cuentas de ahorro y a la vista"
      >
        Ciclo de vida completo: solicitud, aprobación, activación, ingresos, reintegros, retenciones,
        bloqueos, intereses, cargos y cancelación.
      </PageHeader>
      <AccountList kind="savings" />
    </>
  );
}
