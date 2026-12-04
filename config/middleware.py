"""Maxsus Django middlewarelar."""


class HeadRequestMiddleware:
    """HEAD so'rovlarida RFC 9110 bo'yicha javob tanasini (body) bo'shatadi."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.method == 'HEAD':
            if getattr(response, 'streaming', False):
                response.streaming_content = iter(())
                if hasattr(response, 'file_to_stream'):
                    response.file_to_stream = None
            else:
                response.content = b''
        return response
