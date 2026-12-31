import http from 'k6/http';
import { check } from 'k6';
import { Counter } from 'k6/metrics';

const acceptedJobs = new Counter('accepted_jobs');
const rejectedJobs = new Counter('rejected_jobs');

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const VUS = Number(__ENV.VUS || 1);
const ITERATIONS = Number(__ENV.ITERATIONS || 1);

export const options = {
    scenarios: {
        create_generation_jobs: {
            executor: 'per-vu-iterations',
            vus: VUS,
            iterations: ITERATIONS,
            maxDuration: '2m',
        },
    },
};

export default function () {
    const idempotencyKey = `k6-${__VU}-${__ITER}-${Date.now()}`;

    const payload = JSON.stringify({
        product_name: 'K6 Load Test Product',
        prompt: 'Generate a product advertisement for load testing',
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
            'Idempotency-Key': idempotencyKey,
        },
        tags: {
            name: 'POST /api/generate',
        },
    };

    const response = http.post(
        `${BASE_URL}/api/generate`,
        payload,
        params
    );

    const passed = check(response, {
        'status is 202': (r) => r.status === 202,
        'response contains job_id': (r) => {
            try {
                return Boolean(r.json('job_id'));
            } catch (error) {
                return false;
            }
        },
    });

    if (passed) {
        acceptedJobs.add(1);
    } else {
        rejectedJobs.add(1);
        console.error(
            `Request failed: status=${response.status}, body=${response.body}`
        );
    }
}
