/** Defines the public exports for examples/ai-sdk. */

import {config} from '@dotenvx/dotenvx';
import {openai} from '@ai-sdk/openai';
import {generateText} from 'ai';
import {PayPalWorkflows, PayPalAgentToolkit, ALL_TOOLS_ENABLED} from '@paypal/agent-toolkit/ai-sdk';


const envFilePath = process.env.ENV_FILE_PATH || '.env';
config({path: envFilePath});



const ppConfig = {
    clientId: process.env.PAYPAL_CLIENT_ID || '',
    clientSecret: process.env.PAYPAL_CLIENT_SECRET || '',
    configuration: {
        actions: ALL_TOOLS_ENABLED
    }
}

const paypalToolkit = new PayPalAgentToolkit(ppConfig);

const paypalWorkflows = new PayPalWorkflows(ppConfig)


const systemPrompt = `I am a plumber running a small business. I charge $120 per hour plus 50% tax. I use standard parts which typically include a new faucet costing between $50-80 and pipes for about $3 per foot. There is 12% tax for parts. My return URL is: http://localhost:3000/thank-you.`;



const llm = openai('gpt-4o');

(async () => {


    const userPrompt = `Customer needed 3 hours of work and had a standard list of parts for replacing a kitchen faucet. Create an order.`


    const orderSummary = await paypalWorkflows.generateOrder(llm, userPrompt, systemPrompt);
    console.log(orderSummary)


    const {text: orderDetails} = await generateText({
        model: openai('gpt-4o'),
        tools: paypalToolkit.getTools(),
        maxSteps: 10,
        prompt: "Retrieve the details of the order with ID: 4A572180UY881681N",
    });
    console.log(orderDetails)
})();
