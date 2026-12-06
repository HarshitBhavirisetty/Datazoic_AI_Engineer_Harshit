/** Defines configuration.test behavior for the PayPal Agent Toolkit. */

import { isToolAllowed, type Configuration } from './configuration';

describe('isToolAllowed', () => {
  it('allows a configured action', () => {
    const configuration: Configuration = {
      actions: {
        invoices: {
          create: true,
          delete: false,
        },
      },
    };

    expect(isToolAllowed(
      { actions: { invoices: { create: true } } },
      configuration,
    )).toBe(true);
  });

  it('rejects a disabled action', () => {
    const configuration: Configuration = {
      actions: {
        invoices: {
          delete: false,
        },
      },
    };

    expect(isToolAllowed(
      { actions: { invoices: { delete: true } } },
      configuration,
    )).toBe(false);
  });
});
