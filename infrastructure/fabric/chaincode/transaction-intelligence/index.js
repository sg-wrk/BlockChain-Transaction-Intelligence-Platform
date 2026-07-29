'use strict';

const { Contract } = require('fabric-contract-api');

/**
 * TransactionIntelligence chaincode.
 *
 * Models the two things a bank actually puts on a permissioned ledger for this demo:
 *   - Wallets  : a customer's on-ledger account identity (WALLET_<clientId>).
 *   - Transactions : immutable transfer records (TX_<txId>).
 *
 * The heavy analytics (rules, risk scoring, reconciliation) live off-chain in the
 * Python service; the ledger is only the tamper-evident source of truth for events.
 */
class TransactionIntelligence extends Contract {
    // -----------------------------------------------------------------------
    // Wallets
    // -----------------------------------------------------------------------
    async CreateWallet(ctx, clientId, name, balance, dailyLimit, windowStart, windowEnd) {
        const key = this._walletKey(clientId);
        const wallet = {
            docType: 'wallet',
            clientId,
            name,
            balance: Number(balance),
            dailyLimit: Number(dailyLimit),
            expectedWindowStart: Number(windowStart),
            expectedWindowEnd: Number(windowEnd),
            createdBy: ctx.stub.getTxID(),
        };
        await ctx.stub.putState(key, Buffer.from(JSON.stringify(wallet)));
        return JSON.stringify(wallet);
    }

    async ReadWallet(ctx, clientId) {
        const data = await ctx.stub.getState(this._walletKey(clientId));
        if (!data || data.length === 0) {
            throw new Error(`Wallet ${clientId} does not exist`);
        }
        return data.toString();
    }

    async WalletExists(ctx, clientId) {
        const data = await ctx.stub.getState(this._walletKey(clientId));
        return data && data.length > 0;
    }

    // -----------------------------------------------------------------------
    // Transactions
    // -----------------------------------------------------------------------
    async CreateTransaction(ctx, txId, payloadJson) {
        const key = this._txKey(txId);
        const exists = await ctx.stub.getState(key);
        if (exists && exists.length > 0) {
            throw new Error(`Transaction ${txId} already exists`);
        }

        let payload = {};
        try {
            payload = JSON.parse(payloadJson || '{}');
        } catch (err) {
            throw new Error(`Invalid transaction payload JSON: ${err.message}`);
        }

        const record = {
            docType: 'transaction',
            txId,
            clientId: payload.client_id || payload.clientId || null,
            amount: Number(payload.amount || 0),
            hour: Number(payload.hour || 12),
            pattern: payload.pattern || 'routine',
            oracleStatus: payload.oracle_status || payload.oracleStatus || 'approved',
            mintStatus: payload.mint_status || payload.mintStatus || 'ok',
            duplicatePo: Boolean(payload.duplicate_po || payload.duplicatePo || false),
            summary: payload.summary || '',
            scenarioHash: payload.scenario_hash || payload.scenarioHash || txId,
            // Fabric-native provenance
            ledgerTxId: ctx.stub.getTxID(),
            timestamp: ctx.stub.getTxTimestamp().seconds
                ? Number(ctx.stub.getTxTimestamp().seconds.low || ctx.stub.getTxTimestamp().seconds)
                : null,
        };

        await ctx.stub.putState(key, Buffer.from(JSON.stringify(record)));
        return JSON.stringify(record);
    }

    async ReadTransaction(ctx, txId) {
        const data = await ctx.stub.getState(this._txKey(txId));
        if (!data || data.length === 0) {
            throw new Error(`Transaction ${txId} does not exist`);
        }
        return data.toString();
    }

    async GetAllTransactions(ctx) {
        const results = [];
        const iterator = await ctx.stub.getStateByRange('TX_', 'TX_\uffff');
        let res = await iterator.next();
        while (!res.done) {
            const value = res.value.value.toString('utf8');
            try {
                results.push(JSON.parse(value));
            } catch (err) {
                results.push(value);
            }
            res = await iterator.next();
        }
        await iterator.close();
        return JSON.stringify(results);
    }

    // -----------------------------------------------------------------------
    // Helpers
    // -----------------------------------------------------------------------
    _walletKey(clientId) {
        return `WALLET_${clientId}`;
    }

    _txKey(txId) {
        return `TX_${txId}`;
    }
}

module.exports.TransactionIntelligence = TransactionIntelligence;
module.exports.contracts = [TransactionIntelligence];
