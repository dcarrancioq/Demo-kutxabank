/** Datos base sintéticos del entorno de referencia (sin datos productivos): oficina, usuario administrador, tipos de pago, jobs y configuración. */
import { pathToFileURL } from 'node:url';
import { CONFIGURATIONS, JOBS } from '@f04/shared';
import { prisma } from './db';
import { hashPassword } from './auth';

/** Nombre corto observado en la ejecución AS-IS (POST /v1/jobs/short-name/SA_PINT); el resto conserva el nombre del job. */
const SHORT_NAMES: Record<string, string> = { POST_INTEREST_FOR_SAVINGS: 'SA_PINT' };

export async function seed() {
  if (!(await prisma.extOffice.findUnique({ where: { id: 1 } })))
    await prisma.extOffice.create({ data: { id: 1, name: 'Head Office' } });
  const su = await prisma.extRole.upsert({
    where: { name: 'Super user' },
    update: {},
    create: {
      name: 'Super user',
      description: 'This role provides all application permissions.',
      permissions: JSON.stringify(['ALL_FUNCTIONS']),
    },
  });
  if (!(await prisma.extAppUser.findUnique({ where: { username: 'mifos' } })))
    await prisma.extAppUser.create({
      data: {
        username: 'mifos',
        password_hash: hashPassword(process.env.F04_ADMIN_PASSWORD ?? 'password'),
        firstname: 'App',
        lastname: 'Administrator',
        office_id: 1,
        roles: JSON.stringify([su.id]),
        password_never_expires: true,
      },
    });
  if ((await prisma.extPaymentType.count()) === 0)
    await prisma.extPaymentType.createMany({
      data: [
        { name: 'Efectivo', is_cash: true },
        { name: 'Transferencia', is_cash: false },
        { name: 'Cheque', is_cash: false },
      ],
    });
  for (const c of CONFIGURATIONS)
    await prisma.extConfiguration.upsert({
      where: { name: c.name },
      update: {},
      create: {
        name: c.name,
        enabled: c.enabled,
        value: c.value,
        description: c.description,
        trap_door: c.trapDoor,
      },
    });
  for (const j of JOBS.jobs)
    await prisma.extJob.upsert({
      where: { name: j.name },
      update: {},
      create: {
        name: j.name,
        short_name: SHORT_NAMES[j.name] ?? j.name,
        display_name: j.displayName,
        cron: j.cron,
        active: j.active,
      },
    });
}

// En el bundle (dist/server.js) import.meta.url coincide con el punto de entrada: se identifica el script por nombre.
if (
  process.argv[1] &&
  /seed\.ts$/.test(process.argv[1]) &&
  import.meta.url === pathToFileURL(process.argv[1]).href
)
  seed()
    .then(() => prisma.$disconnect())
    .catch(async (e) => {
      console.error(e);
      await prisma.$disconnect();
      process.exit(1);
    });
