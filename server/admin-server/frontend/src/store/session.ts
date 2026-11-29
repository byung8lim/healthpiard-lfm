const KEY = 'lfm.operator.token';
export const session = { getToken: () => sessionStorage.getItem(KEY), setToken: (token: string) => sessionStorage.setItem(KEY, token), clear: () => sessionStorage.removeItem(KEY) };
