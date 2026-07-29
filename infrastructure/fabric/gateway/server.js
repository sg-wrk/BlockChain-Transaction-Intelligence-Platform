'use strict';

/*
 * REST facade over the Hyperledger Fabric Gateway.
 *
 * Why this exists: the modern Fabric client (@hyperledger/fabric-gateway) is
 * Node/Go/Java only. Rather than fight a Python Fabric SDK, we run this tiny
 * service next to the network and let the Python backend talk plain HTTP to it.
 * All Fabric-specific wiring (identities, TLS, gRPC, channels) is contained here.
 *
 * Endpoints:
 *   GET  /health                -> connection status
 *   POST /wallets               -> submit CreateWallet
 *   GET  /wallets/:clientId     -> evaluate ReadWallet
 *   POST /transactions          -> submit CreateTransaction
 *   GET  /transactions          -> evaluate GetAllTransactions
 *   GET  /transactions/:txId    -> evaluate ReadTransaction
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const express = require('express');
const grpc = require('@grpc/grpc-js');
const { connect, signers } = require('@hyperledger/fabric-gateway');

const PORT = process.env.PORT || 3001;
const CHANNEL_NAME = process.env.CHANNEL_NAME || 'mychannel';
const CHAINCODE_NAME = process.env.CHAINCODE_NAME || 'transaction-intelligence';
const MSP_ID = process.env.MSP_ID || 'Org1MSP';
const PEER_ENDPOINT = process.env.PEER_ENDPOINT || 'localhost:7051';
const PEER_HOST_ALIAS = process.env.PEER_HOST_ALIAS || 'peer0.org1.example.com';
const GATEWAY_TLS_ENABLED = (process.env.GATEWAY_TLS_ENABLED || 'true').toLowerCase() !== 'false';

// Test-network default crypto layout (override via env for other topologies).
const CRYPTO_PATH =
    process.env.CRYPTO_PATH ||
    '/fabric/organizations/peerOrganizations/org1.example.com';
const CERT_DIR = process.env.CERT_DIR || path.join(CRYPTO_PATH, 'users/User1@org1.example.com/msp/signcerts');
const KEY_DIR = process.env.KEY_DIR || path.join(CRYPTO_PATH, 'users/User1@org1.example.com/msp/keystore');
const TLS_CERT_PATH = process.env.TLS_CERT_PATH || path.join(CRYPTO_PATH, 'peers/peer0.org1.example.com/tls/ca.crt');

const utf8 = new TextDecoder();

let gatewayState = { connected: false, error: null, gateway: null, client: null, contract: null };

function firstFile(dir) {
    const files = fs.readdirSync(dir);
    if (files.length === 0) {
        throw new Error(`No files found in ${dir}`);
    }
    return path.join(dir, files[0]);
}

async function newGrpcConnection() {
    if (!GATEWAY_TLS_ENABLED) {
        return new grpc.Client(PEER_ENDPOINT, grpc.credentials.createInsecure());
    }

    const tlsRootCert = fs.readFileSync(TLS_CERT_PATH);
    const tlsCredentials = grpc.credentials.createSsl(tlsRootCert);
    return new grpc.Client(PEER_ENDPOINT, tlsCredentials, {
        'grpc.ssl_target_name_override': PEER_HOST_ALIAS,
    });
}

async function buildIdentity() {
    const credentials = fs.readFileSync(firstFile(CERT_DIR));
    return { mspId: MSP_ID, credentials };
}

async function buildSigner() {
    const privateKeyPem = fs.readFileSync(firstFile(KEY_DIR));
    const privateKey = crypto.createPrivateKey(privateKeyPem);
    return signers.newPrivateKeySigner(privateKey);
}

async function connectGateway() {
    const client = await newGrpcConnection();
    const gateway = connect({
        client,
        identity: await buildIdentity(),
        signer: await buildSigner(),
        evaluateOptions: () => ({ deadline: Date.now() + 5000 }),
        endorseOptions: () => ({ deadline: Date.now() + 15000 }),
        submitOptions: () => ({ deadline: Date.now() + 5000 }),
        commitStatusOptions: () => ({ deadline: Date.now() + 60000 }),
    });
    const network = gateway.getNetwork(CHANNEL_NAME);
    const contract = network.getContract(CHAINCODE_NAME);
    gatewayState = { connected: true, error: null, gateway, client, contract };
    console.log(`[gateway] connected to ${CHANNEL_NAME}/${CHAINCODE_NAME} via ${PEER_ENDPOINT}`);
}

async function ensureConnected() {
    if (gatewayState.connected) {
        return;
    }
    await connectGateway();
}

// ---------------------------------------------------------------------------
// HTTP layer
// ---------------------------------------------------------------------------
const app = express();
app.use(express.json());

function sendError(res, err) {
    const detailPayload = {
        message: err?.message,
        code: err?.code,
        details: err?.details,
        cause: err?.cause?.message || null,
    };
    console.error('[gateway] error:', JSON.stringify(detailPayload));
    res.status(503).json({ error: err?.message || 'Unknown gateway error', details: err?.details || null });
}

app.get('/health', (req, res) => {
    res.json({
        status: 'ok',
        connected: gatewayState.connected,
        channel: CHANNEL_NAME,
        chaincode: CHAINCODE_NAME,
        error: gatewayState.error,
    });
});

app.post('/wallets', async (req, res) => {
    try {
        await ensureConnected();
        const b = req.body || {};
        const result = await gatewayState.contract.submitTransaction(
            'CreateWallet',
            String(b.clientId),
            String(b.name || ''),
            String(b.balance ?? 0),
            String(b.dailyLimit ?? 0),
            String(b.windowStart ?? 9),
            String(b.windowEnd ?? 17),
        );
        res.json(JSON.parse(utf8.decode(result)));
    } catch (err) {
        sendError(res, err);
    }
});

app.get('/wallets/:clientId', async (req, res) => {
    try {
        await ensureConnected();
        const result = await gatewayState.contract.evaluateTransaction('ReadWallet', req.params.clientId);
        res.json(JSON.parse(utf8.decode(result)));
    } catch (err) {
        sendError(res, err);
    }
});

app.post('/transactions', async (req, res) => {
    try {
        await ensureConnected();
        const b = req.body || {};
        const txId = String(b.txId || b.scenario_hash || b.hash);
        const result = await gatewayState.contract.submitTransaction(
            'CreateTransaction',
            txId,
            JSON.stringify(b),
        );
        res.json(JSON.parse(utf8.decode(result)));
    } catch (err) {
        sendError(res, err);
    }
});

app.get('/transactions', async (req, res) => {
    try {
        await ensureConnected();
        const result = await gatewayState.contract.evaluateTransaction('GetAllTransactions');
        res.json(JSON.parse(utf8.decode(result)));
    } catch (err) {
        sendError(res, err);
    }
});

app.get('/transactions/:txId', async (req, res) => {
    try {
        await ensureConnected();
        const result = await gatewayState.contract.evaluateTransaction('ReadTransaction', req.params.txId);
        res.json(JSON.parse(utf8.decode(result)));
    } catch (err) {
        sendError(res, err);
    }
});

app.listen(PORT, () => {
    console.log(`[gateway] REST facade listening on :${PORT}`);
    connectGateway().catch((err) => {
        gatewayState.error = err.message;
        console.warn(`[gateway] initial connect failed (will retry on first request): ${err.message}`);
    });
});
