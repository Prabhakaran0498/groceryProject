def calculate_total(cart):
    total = 0

    for item in cart:
        total += item["qty"] * item["price"]

    return total


def number_to_words_inr(amount):
    """Convert amount to Indian Rupees words. e.g., 62.00 -> 'Rupees Sixty Two Only'"""
    ones = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine',
            'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen',
            'Seventeen', 'Eighteen', 'Nineteen']
    tens = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety']

    if amount == 0:
        return "Rupees Zero Only"

    num = int(round(amount))

    def two_digits(n):
        if n < 20:
            return ones[n]
        return tens[n // 10] + (' ' + ones[n % 10] if n % 10 else '')

    def three_digits(n):
        if n >= 100:
            return ones[n // 100] + ' Hundred' + (' ' + two_digits(n % 100) if n % 100 else '')
        return two_digits(n)

    parts = []
    if num >= 10000000:
        parts.append(two_digits(num // 10000000) + ' Crore')
        num %= 10000000
    if num >= 100000:
        parts.append(two_digits(num // 100000) + ' Lakh')
        num %= 100000
    if num >= 1000:
        parts.append(two_digits(num // 1000) + ' Thousand')
        num %= 1000
    if num > 0:
        parts.append(three_digits(num))

    return 'Rupees ' + ' '.join(parts) + ' Only'