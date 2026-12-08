import { PrismaClient } from '@prisma/client';

process.env.DATABASE_URL ??= 'file:./dev.db';

export const prisma = new PrismaClient();
export type Db = PrismaClient;
export type Tx = Omit<PrismaClient, '$connect' | '$disconnect' | '$on' | '$transaction' | '$extends'>;
